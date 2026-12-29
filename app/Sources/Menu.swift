import AppKit

func menu(bench: Bench) -> NSMenu {
    let bar = NSMenu()
    func add(_ title: String, _ items: [NSMenuItem]) -> NSMenu {
        let menu = NSMenu(title: title), top = NSMenuItem()
        menu.items = items
        top.submenu = menu
        bar.addItem(top)
        return menu
    }
    // Without a target an item goes to whatever has the keyboard, the page included.
    func item(_ title: String, _ action: Selector, _ key: String = "", _ modifiers: NSEvent.ModifierFlags = .command, target: AnyObject? = nil) -> NSMenuItem {
        let item = NSMenuItem(title: t(title), action: action, keyEquivalent: key)
        item.keyEquivalentModifierMask = modifiers
        item.target = target
        return item
    }
    _ = add("Etere Hardware Simulator", [
        item("About Etere Hardware Simulator", #selector(NSApplication.orderFrontStandardAboutPanel(_:))),
        .separator(),
        item("Copy MCP Configuration", #selector(Tool.copyConfiguration), target: Tool.shared),
        item("Install Command Line Tool…", #selector(Tool.install), target: Tool.shared),
        .separator(),
        item("Hide Etere Hardware Simulator", #selector(NSApplication.hide(_:)), "h"),
        item("Hide Others", #selector(NSApplication.hideOtherApplications(_:)), "h", [.command, .option]),
        item("Show All", #selector(NSApplication.unhideAllApplications(_:))),
        .separator(),
        item("Quit Etere Hardware Simulator", #selector(NSApplication.terminate(_:)), "q"),
    ])
    _ = add(t("Edit"), [
        item("Undo", Selector(("undo:")), "z"),
        item("Redo", Selector(("redo:")), "z", [.command, .shift]),
        .separator(),
        item("Cut", #selector(NSText.cut(_:)), "x"),
        item("Copy", #selector(NSText.copy(_:)), "c"),
        item("Paste", #selector(NSText.paste(_:)), "v"),
        item("Select All", #selector(NSText.selectAll(_:)), "a"),
    ])
    _ = add(t("View"), [
        item("Reload", #selector(Bench.reload(_:)), "r", target: bench),
        .separator(),
        item("Enter Full Screen", #selector(NSWindow.toggleFullScreen(_:)), "f", [.command, .control]),
    ])
    NSApp.windowsMenu = add(t("Window"), [
        item("Close", #selector(NSWindow.performClose(_:)), "w"),
        item("Minimize", #selector(NSWindow.performMiniaturize(_:)), "m"),
        item("Zoom", #selector(NSWindow.performZoom(_:))),
    ])
    NSApp.helpMenu = add(t("Help"), [
        item("Etere Hardware Simulator on GitHub", #selector(Tool.openProject), target: Tool.shared),
        item("Licences", #selector(Tool.openLicences), target: Tool.shared),
    ])
    return bar
}
