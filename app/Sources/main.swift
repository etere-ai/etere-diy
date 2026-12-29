// Etere Hardware Simulator for the Mac: a window on the page that simulator/server gives, and the Node that runs it.
import AppKit

func t(_ english: String) -> String { NSLocalizedString(english, comment: "") }

final class App: NSObject, NSApplicationDelegate {
    private let bench = Bench()

    func applicationDidFinishLaunching(_: Notification) {
        NSApp.mainMenu = menu(bench: bench)
        bench.show()
    }

    func applicationShouldTerminateAfterLastWindowClosed(_: NSApplication) -> Bool { true }
    func applicationSupportsSecureRestorableState(_: NSApplication) -> Bool { true }
    func applicationWillTerminate(_: Notification) { bench.stop() }
}

let app = App()
NSApplication.shared.delegate = app
NSApp.run()
