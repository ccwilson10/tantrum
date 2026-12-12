#if os(macOS)
import AppKit

let app = NSApplication.shared
let controller = MeltdownController()
app.setActivationPolicy(.accessory)
app.delegate = controller
app.run()
#else
import Foundation

print("Meltdown's menu-bar app requires macOS. Use meltdown-bench or swift test for the portable core.")
#endif
