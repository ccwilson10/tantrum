#if os(macOS)
import AppKit
import QuartzCore

final class RecordingHUD {
    enum State {
        case recording(String)
        case transcribing
        case empty
        case pasted
        case copied
        case warning(String)
        case notice(String)

        var content: (title: String, detail: String?, symbol: String, tint: NSColor) {
            switch self {
            case .recording(let detail): return ("Recording", detail, "waveform", .systemRed)
            case .transcribing: return ("Transcribing", "Finishing on this Mac", "ellipsis", .systemBlue)
            case .empty: return ("No speech detected", "Try again and speak while recording.", "mic.slash", .systemOrange)
            case .pasted: return ("Pasted", "Dictation sent to the active app.", "checkmark", .systemGreen)
            case .copied: return ("Copied to clipboard", "Press ⌘V where you want the text.", "doc.on.clipboard", .systemGreen)
            case .warning(let detail): return ("Meltdown", detail, "exclamationmark", .systemOrange)
            case .notice(let title): return (title, nil, "info", .white)
            }
        }

        var isPersistent: Bool {
            switch self {
            case .recording, .transcribing: return true
            default: return false
            }
        }
    }

    private var panel: NSPanel?
    private var dismissal: DispatchWorkItem?

    func show(_ state: State) {
        guard let screen = NSScreen.main else { return }
        dismissal?.cancel()
        let replacing = panel?.isVisible == true
        panel?.orderOut(nil)

        let content = state.content
        let material = NSVisualEffectView()
        material.material = .hudWindow
        material.blendingMode = .behindWindow
        material.state = .active
        material.appearance = NSAppearance(named: .vibrantDark)
        material.wantsLayer = true
        material.layer?.cornerRadius = 21
        material.layer?.cornerCurve = .continuous
        material.layer?.masksToBounds = true
        material.layer?.borderWidth = 1
        material.layer?.borderColor = NSColor.white.withAlphaComponent(0.17).cgColor

        let badge = NSView(frame: NSRect(x: 0, y: 0, width: 34, height: 34))
        badge.wantsLayer = true
        badge.layer?.cornerRadius = 17
        badge.layer?.backgroundColor = content.tint.withAlphaComponent(0.20).cgColor
        let symbol = NSImage(systemSymbolName: content.symbol, accessibilityDescription: nil)?
            .withSymbolConfiguration(.init(pointSize: 15, weight: .semibold))
        let icon = NSImageView(frame: badge.bounds)
        icon.image = symbol
        icon.contentTintColor = content.tint
        badge.addSubview(icon)
        material.addSubview(badge)

        let reduceMotion = NSWorkspace.shared.accessibilityDisplayShouldReduceMotion
        if case .recording = state, !reduceMotion {
            let pulse = CABasicAnimation(keyPath: "opacity")
            pulse.fromValue = 1.0
            pulse.toValue = 0.48
            pulse.duration = 0.75
            pulse.autoreverses = true
            pulse.repeatCount = .infinity
            pulse.timingFunction = CAMediaTimingFunction(name: .easeInEaseOut)
            badge.layer?.add(pulse, forKey: "recordingPulse")
        }
        if case .transcribing = state {
            let spinner = NSProgressIndicator(frame: NSRect(x: 9, y: 9, width: 16, height: 16))
            spinner.style = .spinning
            spinner.controlSize = .small
            icon.isHidden = !reduceMotion
            if !reduceMotion {
                badge.addSubview(spinner)
                spinner.startAnimation(nil)
            }
        }

        let title = makeLabel(content.title, size: 14, weight: .semibold, color: .white)
        let detail = content.detail.map {
            makeLabel($0, size: 12, weight: .regular, color: .white.withAlphaComponent(0.73))
        }
        let width = max(258, 74 + max(title.fittingSize.width, detail?.fittingSize.width ?? 0))
        let textHeight = title.fittingSize.height + (detail.map { 3 + $0.fittingSize.height } ?? 0)
        let height = max(60, textHeight + 24)
        badge.setFrameOrigin(NSPoint(x: 15, y: (height - 34) / 2))
        title.frame = NSRect(x: 61, y: (height + textHeight) / 2 - title.fittingSize.height,
                             width: width - 74, height: title.fittingSize.height)
        material.addSubview(title)
        if let detail {
            detail.frame = NSRect(x: 61, y: (height - textHeight) / 2,
                                  width: width - 74, height: detail.fittingSize.height)
            material.addSubview(detail)
        }

        let frame = screen.visibleFrame
        let panel = NSPanel(contentRect: NSRect(x: (frame.midX - width / 2).rounded(),
                                                y: frame.minY + 32, width: width, height: height),
                            styleMask: [.borderless, .nonactivatingPanel], backing: .buffered, defer: false)
        panel.level = .floating
        panel.collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary]
        panel.isOpaque = false
        panel.backgroundColor = .clear
        panel.hasShadow = true
        panel.isReleasedWhenClosed = false
        panel.ignoresMouseEvents = true
        panel.contentView = material
        panel.alphaValue = replacing || reduceMotion ? 1 : 0
        panel.orderFrontRegardless()
        self.panel = panel
        if panel.alphaValue == 0 {
            NSAnimationContext.runAnimationGroup {
                $0.duration = 0.14
                panel.animator().alphaValue = 1
            }
        }
        guard !state.isPersistent else { return }
        let work = DispatchWorkItem { [weak self] in self?.dismiss() }
        dismissal = work
        DispatchQueue.main.asyncAfter(deadline: .now() + .seconds(4), execute: work)
    }

    func dismiss() {
        dismissal?.cancel()
        dismissal = nil
        guard let panel else { return }
        self.panel = nil
        if NSWorkspace.shared.accessibilityDisplayShouldReduceMotion {
            panel.orderOut(nil)
        } else {
            NSAnimationContext.runAnimationGroup {
                $0.duration = 0.18
                panel.animator().alphaValue = 0
            } completionHandler: {
                panel.orderOut(nil)
            }
        }
    }

    private func makeLabel(_ text: String, size: CGFloat, weight: NSFont.Weight, color: NSColor) -> NSTextField {
        let label = NSTextField(wrappingLabelWithString: text)
        label.font = .systemFont(ofSize: size, weight: weight)
        label.textColor = color
        label.maximumNumberOfLines = 0
        label.preferredMaxLayoutWidth = 292
        return label
    }
}
#endif
