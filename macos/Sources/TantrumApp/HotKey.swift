#if os(macOS)
import AppKit
import Carbon.HIToolbox

struct Shortcut: Codable, Equatable {
    let key: UInt32
    let modifiers: UInt32
    let label: String

    static let standard = Shortcut(key: UInt32(kVK_Space), modifiers: UInt32(optionKey), label: "⌥Space")

    init(key: UInt32, modifiers: UInt32, label: String) {
        self.key = key
        self.modifiers = modifiers
        self.label = label
    }

    init?(event: NSEvent) {
        let flags = event.modifierFlags.intersection(.deviceIndependentFlagsMask)
        var mask = 0
        var string = ""
        for (flag, bit, symbol): (NSEvent.ModifierFlags, Int, String) in [
            (.control, controlKey, "⌃"), (.option, optionKey, "⌥"),
            (.shift, shiftKey, "⇧"), (.command, cmdKey, "⌘"),
        ] where flags.contains(flag) {
            mask |= bit
            string += symbol
        }
        guard mask & (controlKey | optionKey | cmdKey) != 0,
              let characters = event.charactersIgnoringModifiers, !characters.isEmpty else { return nil }
        let label = characters == " " ? "Space" : characters.uppercased()
        guard label == "Space" || label.allSatisfy({ $0.isLetter || $0.isNumber }) else { return nil }
        self.init(key: UInt32(event.keyCode), modifiers: UInt32(mask), label: string + label)
    }
}

final class HotKey {
    private static let id = EventHotKeyID(signature: 0x544E5452, id: 1)
    private var handler: EventHandlerRef?
    private var hotKey: EventHotKeyRef?
    private(set) var status: OSStatus = noErr
    var changed: ((Bool) -> Void)?

    init() {
        let types = [
            EventTypeSpec(eventClass: OSType(kEventClassKeyboard), eventKind: UInt32(kEventHotKeyPressed)),
            EventTypeSpec(eventClass: OSType(kEventClassKeyboard), eventKind: UInt32(kEventHotKeyReleased)),
        ]
        status = types.withUnsafeBufferPointer {
            InstallEventHandler(GetApplicationEventTarget(), { _, event, context in
                guard let event, let context else { return OSStatus(eventNotHandledErr) }
                var id = EventHotKeyID()
                let status = GetEventParameter(event, EventParamName(kEventParamDirectObject),
                                               EventParamType(typeEventHotKeyID), nil,
                                               UInt32(MemoryLayout<EventHotKeyID>.size), nil, &id)
                guard status == noErr, id.signature == HotKey.id.signature, id.id == HotKey.id.id else {
                    return OSStatus(eventNotHandledErr)
                }
                let receiver = Unmanaged<HotKey>.fromOpaque(context).takeUnretainedValue()
                receiver.changed?(GetEventKind(event) == UInt32(kEventHotKeyPressed))
                return noErr
            }, UInt32($0.count), $0.baseAddress, Unmanaged.passUnretained(self).toOpaque(), &handler)
        }
    }

    func register(_ shortcut: Shortcut) {
        unregister()
        guard handler != nil else { return }
        status = RegisterEventHotKey(shortcut.key, shortcut.modifiers, Self.id, GetApplicationEventTarget(), 0, &hotKey)
    }

    func unregister() {
        if let hotKey { UnregisterEventHotKey(hotKey) }
        hotKey = nil
    }

    deinit {
        unregister()
        if let handler { RemoveEventHandler(handler) }
    }
}
#endif
