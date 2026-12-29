import AppKit

/// The command in the bundle: the app starts the server with it, terminals and MCP clients get everything else from it.
let tool = Bundle.main.resourceURL!.appending(path: "etere-simulator")

/// What the menus do with the command, and the two links under Help.
final class Tool: NSObject {
    static let shared = Tool()

    @objc func copyConfiguration() {
        guard settled() else { return }
        let configuration = ["mcpServers": ["etere-simulator": Entry(command: tool.path, args: ["mcp"])]]
        let writer = JSONEncoder()
        writer.outputFormatting = [.prettyPrinted, .sortedKeys, .withoutEscapingSlashes]
        NSPasteboard.general.clearContents()
        NSPasteboard.general.setString(String(decoding: try! writer.encode(configuration), as: UTF8.self), forType: .string)
        say("MCP configuration copied", t("Paste it into the MCP settings of your AI program. If you move the app, copy it again."))
    }

    private struct Entry: Encodable { let command: String, args: [String] }

    @objc func install() {
        guard settled() else { return }
        let files = FileManager.default
        let folder = files.homeDirectoryForCurrentUser.appending(path: ".local/bin"), link = folder.appending(path: "etere-simulator")
        do {
            try files.createDirectory(at: folder, withIntermediateDirectories: true)
            // attributesOfItem does not follow links, so a link to an app that has been moved is found too.
            if (try? files.attributesOfItem(atPath: link.path)) != nil {
                let old = try? files.destinationOfSymbolicLink(atPath: link.path)
                guard let old, old.hasSuffix(".app/Contents/Resources/etere-simulator") else {
                    return say("The link was not made", String(format: t("%@ already exists and is not a link made by this app. Move it away and try again."), link.path))
                }
                try files.removeItem(at: link)
            }
            try files.createSymbolicLink(at: link, withDestinationURL: tool)
        } catch { return say("The link was not made", error.localizedDescription) }
        DispatchQueue.global().async {
            let found = Self.path().contains(folder.path)
            DispatchQueue.main.async {
                let help = found ? t("Open a terminal and type etere-simulator --help.")
                    : String(format: t("The link is %@, but that folder is not in your PATH. Add this line to the configuration of your shell (~/.zshrc for zsh), then open a new terminal:"), link.path)
                        + "\n\nexport PATH=\"$HOME/.local/bin:$PATH\""
                self.say("etere-simulator is installed", help)
            }
        }
    }

    @objc func openProject() { NSWorkspace.shared.open(URL(string: "https://github.com/etere-ai/etere-diy")!) }
    @objc func openLicences() { NSWorkspace.shared.open(Bundle.main.resourceURL!.appending(path: "licenses")) }

    /// The folders in the PATH of a terminal. An app started from the Finder has another one, so the shell is asked.
    private static func path() -> [String] {
        let shell = Process(), output = Pipe()
        shell.executableURL = URL(filePath: ProcessInfo.processInfo.environment["SHELL"] ?? "/bin/zsh")
        shell.arguments = ["-l", "-i", "-c", "/usr/bin/printenv PATH"]
        shell.standardInput = FileHandle.nullDevice
        shell.standardOutput = output
        shell.standardError = FileHandle.nullDevice
        guard (try? shell.run()) != nil else { return [] }
        // Somebody's configuration may wait for an answer that will not come.
        DispatchQueue.global().asyncAfter(deadline: .now() + 5) { if shell.isRunning { kill(shell.processIdentifier, SIGKILL) } }
        let said = String(decoding: output.fileHandleForReading.readDataToEndOfFile(), as: UTF8.self)
        return said.split(whereSeparator: { ":\n".contains($0) }).map(String.init)
    }

    /// Whether the app is where it will still be tomorrow. A disk image and the copy macOS makes of an app just downloaded are read-only.
    private func settled() -> Bool {
        guard (try? tool.resourceValues(forKeys: [.volumeIsReadOnlyKey]).volumeIsReadOnly) == true else { return true }
        say("Move Etere Hardware Simulator to Applications first", t("It is running from the disk image or from a temporary place, and that path will be gone later. Drag the app to Applications, open it from there and try again."))
        return false
    }

    private func say(_ title: String, _ text: String) {
        let alert = NSAlert()
        alert.messageText = t(title)
        alert.informativeText = text
        alert.runModal()
    }
}
