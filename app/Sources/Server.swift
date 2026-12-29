import Foundation

/// One run of the simulator's server. A second try is a new Server.
final class Server {
    /// The last lines it wrote, for the window to show when something goes wrong.
    private(set) var log: [String] = []
    var onPage: (URL) -> Void = { _ in }
    var onEnd: () -> Void = {}

    private let process = Process()
    // Held open for as long as the app lives: the server leaves when it closes, so a crash of the app does not leave it behind.
    private let leash = Pipe()
    private var rest = Data()

    func start() throws {
        let output = Pipe()
        process.executableURL = tool
        // Options of the command work on the app too: open -a "Etere Hardware Simulator" --args --lan --rigctld=0
        process.arguments = ["--app", "--no-browser"] + CommandLine.arguments.dropFirst().filter { $0.hasPrefix("--") }
        process.standardInput = leash
        process.standardOutput = output
        process.standardError = output
        output.fileHandleForReading.readabilityHandler = { [weak self] handle in
            let bytes = handle.availableData
            if bytes.isEmpty { handle.readabilityHandler = nil }
            DispatchQueue.main.async { self?.hear(bytes) }
        }
        process.terminationHandler = { [weak self] _ in
            // The lines that say why it ended can still be in the pipe.
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.3) { self?.onEnd() }
        }
        try process.run()
    }

    func stop() {
        onPage = { _ in }
        onEnd = {}
        if process.isRunning { process.terminate() }
    }

    private func hear(_ bytes: Data) {
        rest += bytes
        while let end = rest.firstIndex(of: 10) {
            let line = String(decoding: rest[rest.startIndex..<end], as: UTF8.self)
            rest = Data(rest[(end + 1)...])
            log = (log + [line]).suffix(40)
            if line.hasPrefix("page "), let url = URL(string: line.dropFirst(5).trimmingCharacters(in: .whitespaces)) { onPage(url) }
        }
    }
}
