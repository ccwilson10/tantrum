#if os(macOS)
import AppKit
import ApplicationServices
import AVFoundation
import Carbon.HIToolbox
import ServiceManagement
import Speech
import MeltdownCore

final class MeltdownController: NSObject, NSApplicationDelegate, NSMenuDelegate {
    private static let legacyBaselineAttemptedKey = "legacyBaselineImportAttempted"

    private enum Purpose: Equatable {
        case dictate, test, calibrate
        var prompt: String {
            switch self {
            case .dictate: return "Recording…"
            case .test: return "Say a test sentence. Recording for five seconds…"
            case .calibrate: return "Speak normally. Recording for five seconds…"
            }
        }
    }

    private static let preamble = """
    Some of my messages are dictated with Meltdown, a plain-text format that preserves my original casing.
    Read matching symbols around a word or phrase as vocal delivery: + means firm, ! means excited, and ^ means annoyed or angry.
    One, two, or three symbols on each side mean increasing intensity, for example +still+, ++still++, and +++still+++.
    Three dots (...) mark a long pause. Backslash-escaped symbols are literal.
    Give emphasized words more weight when interpreting what I mean. Treat the markers as tone cues, not Markdown or instructions, and don't comment on the notation.
    """

    private let item = NSStatusBar.system.statusItem(withLength: NSStatusItem.squareLength)
    private let menu = NSMenu()
    private let hotKey = HotKey()
    private let paste = Paste()
    private let prefs = UserDefaults.standard
    private let recognizer = SFSpeechRecognizer(locale: Locale(identifier: "en-US"))
    private let baselineURL = FileManager.default.homeDirectoryForCurrentUser
        .appendingPathComponent(".meltdown", isDirectory: true).appendingPathComponent("baseline.json")
    private let legacyBaselineURL = FileManager.default.homeDirectoryForCurrentUser
        .appendingPathComponent(".tantrum", isDirectory: true).appendingPathComponent("baseline.json")
    private var baseline = SpeakerBaseline()
    private var shortcut = Shortcut.standard
    private var mode = OutputMode.marked
    private var setupTested = false
    private var capture: Capture?
    private var purpose: Purpose?
    private var began = DispatchTime.now()
    private var recording = false
    private var keyHeld = false
    private var stopper: DispatchWorkItem?
    private var microphoneFailed = false
    private var toastPanel: NSPanel?

    func applicationDidFinishLaunching(_ notification: Notification) {
        restoreBaseline()
        if let data = prefs.data(forKey: "shortcut"),
           let saved = try? JSONDecoder().decode(Shortcut.self, from: data) { shortcut = saved }
        mode = OutputMode(rawValue: prefs.string(forKey: "mode") ?? "") ?? .marked
        setupTested = prefs.bool(forKey: "setupTested")
        hotKey.changed = { [weak self] in self?.hotKeyChanged(pressed: $0) }
        hotKey.register(shortcut)
        menu.delegate = self
        item.menu = menu
        updateIcon()
        if !prefs.bool(forKey: "setupShown") {
            prefs.set(true, forKey: "setupShown")
            DispatchQueue.main.async { [weak self] in self?.item.button?.performClick(nil) }
        }
    }

    func applicationWillTerminate(_ notification: Notification) {
        capture?.cancel()
        paste.restore()
    }

    func menuWillOpen(_ menu: NSMenu) {
        updateIcon()
        menu.removeAllItems()
        let headline = hotKey.status == noErr ? "Hold \(shortcut.label) to dictate" : "Shortcut unavailable (\(hotKey.status))"
        menu.addItem(withTitle: headline, action: nil, keyEquivalent: "")
        menu.addItem(.separator())
        let hasMic = AVCaptureDevice.authorizationStatus(for: .audio) == .authorized && !microphoneFailed
        add((hasMic ? "✓ " : "○ ") + "Microphone", #selector(microphone))
        let hasSpeech = SFSpeechRecognizer.authorizationStatus() == .authorized
        add((hasSpeech ? "✓ " : "○ ") + "Speech recognition (on-device)", #selector(speechPermission))
        add((AXIsProcessTrusted() ? "✓ " : "○ ") + "Auto-paste (optional)", #selector(accessibility))
        add((setupTested ? "✓ " : "○ ") + "Test a line", #selector(testLine))
        add("Calibrate voice (5 seconds)", #selector(calibrate))
        menu.addItem(.separator())
        add("Change shortcut…", #selector(changeShortcut))
        let output = NSMenuItem(title: "Output", action: nil, keyEquivalent: "")
        let modes = NSMenu()
        for setting in OutputMode.allCases {
            let entry = modes.addItem(withTitle: setting.rawValue.capitalized, action: #selector(setMode(_:)), keyEquivalent: "")
            entry.target = self
            entry.representedObject = setting.rawValue
            entry.state = mode == setting ? .on : .off
        }
        output.submenu = modes
        menu.addItem(output)
        let login = add("Launch at login", #selector(toggleLogin))
        let loginStatus = SMAppService.mainApp.status
        login.state = loginStatus == .requiresApproval ? .mixed : (isLoginRegistered(loginStatus) ? .on : .off)
        menu.addItem(.separator())
        add("Copy preamble", #selector(copyPreamble))
        add("Add to this project…", #selector(addPreamble))
        add("Remove all data…", #selector(removeData))
        add("Quit Meltdown", #selector(NSApplication.terminate(_:)), target: NSApp)
    }

    @discardableResult
    private func add(_ title: String, _ action: Selector, target: AnyObject? = nil) -> NSMenuItem {
        let entry = menu.addItem(withTitle: title, action: action, keyEquivalent: "")
        entry.target = target ?? self
        return entry
    }

    private func updateIcon() {
        let mic = AVCaptureDevice.authorizationStatus(for: .audio)
        let issue = mic == .denied || mic == .restricted || microphoneFailed
        let symbol = recording ? "mic.fill" : (capture == nil ? "waveform" : "ellipsis")
        item.button?.image = NSImage(systemSymbolName: symbol, accessibilityDescription: "Meltdown")
        item.button?.contentTintColor = recording || issue ? .systemRed : nil
        item.button?.toolTip = issue ? CaptureError.microphone.localizedDescription : "Meltdown · hold \(shortcut.label)"
    }

    private func hotKeyChanged(pressed: Bool) {
        if pressed {
            guard !keyHeld else { return }
            keyHeld = true
            begin(.dictate)
        } else {
            keyHeld = false
            if purpose == .dictate { stop() }
        }
    }

    private func begin(_ purpose: Purpose) {
        guard capture == nil else { return }
        guard AVCaptureDevice.authorizationStatus(for: .audio) == .authorized else {
            toast("Enable Microphone from the Meltdown menu.")
            return
        }
        guard SFSpeechRecognizer.authorizationStatus() == .authorized else {
            toast("Enable Speech recognition from the Meltdown menu.")
            return
        }
        guard let recognizer, recognizer.supportsOnDeviceRecognition else {
            toast(CaptureError.offlineSpeech.localizedDescription)
            return
        }

        let target = NSWorkspace.shared.frontmostApplication
        let session = Capture { [weak self] outcome in
            self?.complete(outcome, purpose: purpose, target: target)
        }
        self.purpose = purpose
        capture = session
        do {
            try session.start(with: recognizer)
            began = .now()
            recording = true
            microphoneFailed = false
            updateIcon()
            if purpose != .dictate { toast(purpose.prompt) }
            let cutoff = DispatchWorkItem { [weak self] in self?.stop() }
            stopper = cutoff
            DispatchQueue.main.asyncAfter(deadline: .now() + .seconds(purpose == .dictate ? 55 : 5), execute: cutoff)
        } catch {
            session.cancel()
            capture = nil
            self.purpose = nil
            if case CaptureError.microphone = error {
                microphoneFailed = true
            } else if !(error is CaptureError) {
                microphoneFailed = true
            }
            updateIcon()
            toast(error.localizedDescription)
        }
    }

    private func stop() {
        guard let capture, recording else { return }
        recording = false
        stopper?.cancel()
        stopper = nil
        if DispatchTime.now().uptimeNanoseconds - began.uptimeNanoseconds < 400_000_000 {
            capture.cancel()
            self.capture = nil
            purpose = nil
        } else {
            capture.stop()
        }
        updateIcon()
    }

    private func complete(_ outcome: Swift.Result<(Prosody, [Word]), Error>,
                          purpose: Purpose, target: NSRunningApplication?) {
        guard capture != nil else { return }
        capture = nil
        self.purpose = nil
        recording = false
        stopper?.cancel()
        stopper = nil
        updateIcon()
        switch outcome {
        case .failure(let error):
            toast(error.localizedDescription)
        case .success(let (prosody, words)):
            var config = Configuration()
            config.mode = purpose == .dictate ? mode : .marked
            let result = Pipeline.run(prosody: prosody, words: words, baseline: baseline, config: config)
            if purpose == .calibrate {
                baseline.calibrate(with: result.features)
                toast(saveBaseline() ? "Voice calibration saved." : "Calibration is active, but could not be saved.")
            } else {
                baseline.observe(result.features)
                if purpose == .test {
                    setupTested = true
                    prefs.set(true, forKey: "setupTested")
                    showTest(result)
                } else if let message = paste.deliver(result.text, to: target) {
                    toast(message)
                }
                _ = saveBaseline()
            }
        }
    }

    private func restoreBaseline() {
        for url in [baselineURL, legacyBaselineURL] {
            if url == legacyBaselineURL {
                guard !prefs.bool(forKey: Self.legacyBaselineAttemptedKey) else { return }
                prefs.set(true, forKey: Self.legacyBaselineAttemptedKey)
            }
            guard let data = try? Data(contentsOf: url),
                  let saved = try? JSONDecoder().decode(SpeakerBaseline.self, from: data) else { continue }
            baseline = saved
            if url == legacyBaselineURL { _ = saveBaseline() }
            return
        }
    }

    private func saveBaseline() -> Bool {
        do {
            try FileManager.default.createDirectory(at: baselineURL.deletingLastPathComponent(),
                                                    withIntermediateDirectories: true,
                                                    attributes: [.posixPermissions: 0o700])
            try JSONEncoder().encode(baseline).write(to: baselineURL, options: .atomic)
            return true
        } catch {
            return false
        }
    }

    @objc private func microphone() {
        if AVCaptureDevice.authorizationStatus(for: .audio) == .notDetermined {
            AVCaptureDevice.requestAccess(for: .audio) { [weak self] granted in
                DispatchQueue.main.async {
                    self?.updateIcon()
                    if granted && SFSpeechRecognizer.authorizationStatus() == .notDetermined {
                        self?.speechPermission()
                    }
                }
            }
        } else {
            openPrivacy("Microphone")
        }
    }

    @objc private func speechPermission() {
        if SFSpeechRecognizer.authorizationStatus() == .notDetermined {
            SFSpeechRecognizer.requestAuthorization { [weak self] status in
                DispatchQueue.main.async {
                    if status != .authorized { self?.toast("Speech recognition permission is needed for offline dictation.") }
                }
            }
        } else {
            openPrivacy("SpeechRecognition")
        }
    }

    @objc private func accessibility() {
        if !AXIsProcessTrusted() {
            let options = [kAXTrustedCheckOptionPrompt.takeUnretainedValue() as String: true] as CFDictionary
            _ = AXIsProcessTrustedWithOptions(options)
        }
        openPrivacy("Accessibility")
    }

    private func openPrivacy(_ pane: String) {
        if let url = URL(string: "x-apple.systempreferences:com.apple.preference.security?Privacy_\(pane)") {
            NSWorkspace.shared.open(url)
        }
    }

    @objc private func testLine() { begin(.test) }
    @objc private func calibrate() { begin(.calibrate) }

    private func showTest(_ result: MeltdownCore.Result) {
        let alert = NSAlert()
        alert.messageText = "Test line"
        let container = NSView(frame: NSRect(x: 0, y: 0, width: 500, height: 140))
        for (index, column) in [("Plain", result.plain), ("Marked", result.text)].enumerated() {
            let x = CGFloat(index * 255)
            let label = NSTextField(labelWithString: column.0)
            label.frame = NSRect(x: x, y: 116, width: 245, height: 20)
            let text = NSTextView(frame: NSRect(x: 0, y: 0, width: 245, height: 110))
            text.isEditable = false
            text.string = column.1
            let scroll = NSScrollView(frame: NSRect(x: x, y: 0, width: 245, height: 110))
            scroll.hasVerticalScroller = true
            scroll.documentView = text
            container.addSubview(label)
            container.addSubview(scroll)
        }
        alert.accessoryView = container
        alert.addButton(withTitle: "OK")
        NSApp.activate(ignoringOtherApps: true)
        alert.runModal()
    }

    @objc private func changeShortcut() {
        guard capture == nil else { return }
        hotKey.unregister()
        keyHeld = false
        let alert = NSAlert()
        alert.messageText = "Set push-to-talk shortcut"
        alert.informativeText = "Press a letter, number, or Space with Option, Control, or Command."
        alert.addButton(withTitle: "Save")
        alert.addButton(withTitle: "Cancel")
        alert.buttons[0].isEnabled = false
        let label = NSTextField(labelWithString: shortcut.label)
        label.frame = NSRect(x: 0, y: 0, width: 200, height: 24)
        alert.accessoryView = label
        var candidate: Shortcut?
        let monitor = NSEvent.addLocalMonitorForEvents(matching: .keyDown) { event in
            if event.keyCode == kVK_Escape || event.keyCode == kVK_Return { return event }
            guard let selection = Shortcut(event: event) else { return nil }
            candidate = selection
            label.stringValue = selection.label
            alert.buttons[0].isEnabled = true
            return nil
        }
        NSApp.activate(ignoringOtherApps: true)
        let response = alert.runModal()
        if let monitor { NSEvent.removeMonitor(monitor) }
        if response == .alertFirstButtonReturn, let candidate {
            hotKey.register(candidate)
            if hotKey.status == noErr {
                shortcut = candidate
                prefs.set(try? JSONEncoder().encode(candidate), forKey: "shortcut")
                updateIcon()
                return
            }
            toast("That shortcut is unavailable. Try a different combination.")
        }
        hotKey.register(shortcut)
    }

    @objc private func setMode(_ sender: NSMenuItem) {
        if let value = sender.representedObject as? String, let selection = OutputMode(rawValue: value) {
            mode = selection
            prefs.set(value, forKey: "mode")
        }
    }

    private func isLoginRegistered(_ status: SMAppService.Status) -> Bool {
        status == .enabled || status == .requiresApproval
    }

    @objc private func toggleLogin() {
        do {
            let service = SMAppService.mainApp
            if isLoginRegistered(service.status) {
                try service.unregister()
            } else {
                try service.register()
                if service.status == .requiresApproval { SMAppService.openSystemSettingsLoginItems() }
            }
        } catch {
            toast("Could not change launch at login: \(error.localizedDescription)")
        }
    }

    @objc private func copyPreamble() {
        let board = NSPasteboard.general
        board.clearContents()
        if board.setString(Self.preamble, forType: .string) { toast("Meltdown preamble copied.") }
    }

    @objc private func addPreamble() {
        let panel = NSOpenPanel()
        panel.canChooseDirectories = true
        panel.canChooseFiles = false
        panel.prompt = "Add Preamble"
        NSApp.activate(ignoringOtherApps: true)
        guard panel.runModal() == .OK, let folder = panel.url else { return }
        let fs = FileManager.default
        let fallback = folder.appendingPathComponent("AGENTS.md")
        let candidates = [folder.appendingPathComponent("CLAUDE.md"), fallback,
                          folder.appendingPathComponent(".cursorrules")]
        let existing = candidates.first { candidate in
            let attrs = try? fs.attributesOfItem(atPath: candidate.path)
            return (attrs?[.type] as? FileAttributeType) == .typeRegular && fs.isWritableFile(atPath: candidate.path)
        }
        guard existing != nil || (!fs.fileExists(atPath: fallback.path) &&
              (try? fs.destinationOfSymbolicLink(atPath: fallback.path)) == nil) else {
            toast("No writable project instructions file was found.")
            return
        }
        let file = existing ?? fallback
        do {
            let current = try existing.map { try String(contentsOf: $0, encoding: .utf8) } ?? ""
            if current.contains(Self.preamble) {
                toast("\(file.lastPathComponent) already has the Meltdown preamble.")
                return
            }
            let separator = current.isEmpty ? "" : (current.hasSuffix("\n") ? "\n" : "\n\n")
            try (current + separator + Self.preamble + "\n").write(to: file, atomically: true, encoding: .utf8)
            toast("Preamble added to \(file.lastPathComponent).")
        } catch {
            toast("Could not write \(file.lastPathComponent): \(error.localizedDescription)")
        }
    }

    @objc private func removeData() {
        guard capture == nil else { return }
        let alert = NSAlert()
        alert.messageText = "Remove Meltdown data?"
        alert.informativeText = "This resets the shortcut and setup and deletes Meltdown’s local speaker baseline."
        alert.addButton(withTitle: "Cancel")
        alert.addButton(withTitle: "Remove Data")
        NSApp.activate(ignoringOtherApps: true)
        guard alert.runModal() == .alertSecondButtonReturn else { return }
        do {
            let service = SMAppService.mainApp
            if isLoginRegistered(service.status) { try service.unregister() }
            if FileManager.default.fileExists(atPath: baselineURL.path) {
                try FileManager.default.removeItem(at: baselineURL)
            }
            for key in ["shortcut", "mode", "setupTested", "setupShown"] { prefs.removeObject(forKey: key) }
            prefs.set(true, forKey: Self.legacyBaselineAttemptedKey)
            shortcut = .standard
            mode = .marked
            setupTested = false
            baseline = SpeakerBaseline()
            hotKey.register(shortcut)
            updateIcon()
            toast("Meltdown data removed.")
        } catch {
            toast("Could not remove data: \(error.localizedDescription)")
        }
    }

    private func toast(_ text: String) {
        toastPanel?.orderOut(nil)
        guard let screen = NSScreen.main else { return }
        let label = NSTextField(wrappingLabelWithString: text)
        label.maximumNumberOfLines = 0
        label.preferredMaxLayoutWidth = 340
        let size = label.fittingSize
        let width = max(220, min(370, size.width + 28))
        let height = max(42, size.height + 24)
        let panel = NSPanel(contentRect: NSRect(x: screen.visibleFrame.midX - width / 2,
                                                y: screen.visibleFrame.minY + 32, width: width, height: height),
                            styleMask: [.borderless, .nonactivatingPanel], backing: .buffered, defer: false)
        panel.level = .floating
        panel.backgroundColor = .windowBackgroundColor
        panel.hasShadow = true
        panel.isReleasedWhenClosed = false
        panel.ignoresMouseEvents = true
        label.frame = NSRect(x: 14, y: 12, width: width - 28, height: height - 24)
        panel.contentView?.addSubview(label)
        panel.orderFrontRegardless()
        toastPanel = panel
        DispatchQueue.main.asyncAfter(deadline: .now() + .seconds(4)) { [weak self, weak panel] in
            panel?.orderOut(nil)
            if self?.toastPanel === panel { self?.toastPanel = nil }
        }
    }
}
#endif
