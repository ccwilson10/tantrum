#if os(macOS)
import AppKit
import ApplicationServices
import Carbon.HIToolbox

final class Paste {
    private let clipboard = NSPasteboard.general
    private var pending: (items: [NSPasteboardItem], changeCount: Int)?
    private var restoration: DispatchWorkItem?

    func deliver(_ text: String, to target: NSRunningApplication?) -> String? {
        restore()
        let canPaste = AXIsProcessTrusted() && target != nil &&
            target?.processIdentifier == NSWorkspace.shared.frontmostApplication?.processIdentifier &&
            !IsSecureEventInputEnabled() && !hasSecureField(in: target)
        let previous = canPaste ? captureItems() : nil
        let terminalIDs: Set<String> = ["com.apple.Terminal", "com.googlecode.iterm2", "dev.warp.Warp-Stable",
                                        "net.kovidgoyal.kitty", "org.alacritty", "com.mitchellh.ghostty"]
        let terminal = target?.bundleIdentifier.map { terminalIDs.contains($0) } ?? false
        let output = terminal ? text.split(whereSeparator: \.isNewline).joined(separator: " ") : text

        clipboard.clearContents()
        guard clipboard.setString(output, forType: .string) else { return "Could not write to the clipboard." }
        guard let previous, let pid = target?.processIdentifier,
              let source = CGEventSource(stateID: .combinedSessionState),
              let down = CGEvent(keyboardEventSource: source, virtualKey: CGKeyCode(kVK_ANSI_V), keyDown: true),
              let up = CGEvent(keyboardEventSource: source, virtualKey: CGKeyCode(kVK_ANSI_V), keyDown: false)
        else { return "Copied to clipboard. Press ⌘V where you want the text." }
        down.flags = .maskCommand
        up.flags = .maskCommand
        guard NSWorkspace.shared.frontmostApplication?.processIdentifier == pid, !IsSecureEventInputEnabled()
        else { return "Copied to clipboard. Press ⌘V where you want the text." }
        pending = (previous, clipboard.changeCount)
        down.postToPid(pid)
        up.postToPid(pid)

        let restore = DispatchWorkItem { [weak self] in self?.restore() }
        restoration = restore
        DispatchQueue.main.asyncAfter(deadline: .now() + .milliseconds(terminal ? 500 : 300), execute: restore)
        return nil
    }

    func restore() {
        restoration?.cancel()
        restoration = nil
        defer { pending = nil }
        guard let pending, pending.changeCount == clipboard.changeCount else { return }
        clipboard.clearContents()
        if !pending.items.isEmpty { clipboard.writeObjects(pending.items) }
    }

    private func captureItems() -> [NSPasteboardItem]? {
        var items: [NSPasteboardItem] = []
        for item in clipboard.pasteboardItems ?? [] {
            let copy = NSPasteboardItem()
            for type in item.types {
                guard let data = item.data(forType: type), copy.setData(data, forType: type) else { return nil }
            }
            items.append(copy)
        }
        return items
    }

    private func hasSecureField(in target: NSRunningApplication?) -> Bool {
        guard let target else { return false }
        let app = AXUIElementCreateApplication(target.processIdentifier)
        AXUIElementSetMessagingTimeout(app, 0.1)
        var value: CFTypeRef?
        guard AXUIElementCopyAttributeValue(app, kAXFocusedUIElementAttribute as CFString, &value) == .success,
              let value, CFGetTypeID(value) == AXUIElementGetTypeID() else { return false }
        let field = unsafeDowncast(value, to: AXUIElement.self)
        var subrole: CFTypeRef?
        return AXUIElementCopyAttributeValue(field, kAXSubroleAttribute as CFString, &subrole) == .success &&
            (subrole as? String) == kAXSecureTextFieldSubrole
    }
}
#endif
