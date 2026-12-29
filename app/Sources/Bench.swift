import AppKit
import WebKit

/// The window: the page of the simulator or, when there is none, why.
final class Bench: NSObject, WKNavigationDelegate, WKUIDelegate, WKDownloadDelegate {
    private let window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 1280, height: 860),
                                  styleMask: [.titled, .closable, .miniaturizable, .resizable], backing: .buffered, defer: false)
    private let web = WKWebView()
    private var server: Server?
    private var page: URL?
    private var late: Timer?

    override init() {
        super.init()
        web.navigationDelegate = self
        web.uiDelegate = self
        web.underPageBackgroundColor = .deep
        window.title = "Etere Hardware Simulator"
        window.appearance = NSAppearance(named: .darkAqua)
        window.backgroundColor = .deep
        window.contentMinSize = NSSize(width: 900, height: 640)
        window.isReleasedWhenClosed = false
        window.tabbingMode = .disallowed
        window.center()
        window.setFrameAutosaveName("Bench")
    }

    func show() {
        window.makeKeyAndOrderFront(nil)
        start()
    }

    func stop() { server?.stop() }

    @objc func reload(_: Any?) { if page == nil { start() } else { web.reload() } }

    @objc private func start() {
        server?.stop()
        page = nil
        let label = NSTextField(labelWithString: t("Starting the simulator…"))
        label.textColor = .secondaryLabelColor
        put(label)
        let server = Server()
        self.server = server
        server.onPage = { [weak self] url in
            self?.page = url
            self?.web.load(URLRequest(url: url))
        }
        server.onEnd = { [weak self] in self?.fail(t("The simulator stopped")) }
        late?.invalidate()
        late = .scheduledTimer(withTimeInterval: 15, repeats: false) { [weak self] _ in self?.fail(t("The simulator did not start")) }
        do { try server.start() } catch { fail(t("The simulator did not start"), error.localizedDescription) }
    }

    private func fail(_ title: String, _ why: String? = nil) {
        late?.invalidate()
        server?.stop()
        page = nil
        let head = NSTextField(labelWithString: title)
        head.font = .systemFont(ofSize: 22, weight: .semibold)
        let help = NSTextField(wrappingLabelWithString: t("This is the last thing it said. You can try again: nothing has to be reinstalled."))
        let scroll = NSTextView.scrollableTextView(), text = scroll.documentView as! NSTextView
        text.isEditable = false
        text.font = .monospacedSystemFont(ofSize: 12, weight: .regular)
        text.textColor = .amber
        text.backgroundColor = .black
        text.textContainerInset = NSSize(width: 8, height: 8)
        let said = (server?.log ?? []) + [why].compactMap { $0 }
        text.string = said.isEmpty ? t("It said nothing.") : said.joined(separator: "\n")
        text.scrollToEndOfDocument(nil)
        let again = NSButton(title: t("Try Again"), target: self, action: #selector(start))
        again.keyEquivalent = "\r"
        let stack = NSStackView(views: [head, help, scroll, again])
        stack.orientation = .vertical
        stack.alignment = .leading
        stack.spacing = 14
        put(stack)
        NSLayoutConstraint.activate([
            scroll.widthAnchor.constraint(equalTo: stack.widthAnchor), scroll.heightAnchor.constraint(equalToConstant: 240),
            stack.widthAnchor.constraint(equalTo: window.contentView!.widthAnchor, multiplier: 0.8),
        ])
    }

    /// `view` in the middle of the window, instead of what is there.
    private func put(_ view: NSView) {
        let whole = NSView()
        view.translatesAutoresizingMaskIntoConstraints = false
        whole.addSubview(view)
        window.contentView = whole
        NSLayoutConstraint.activate([view.centerXAnchor.constraint(equalTo: whole.centerXAnchor), view.centerYAnchor.constraint(equalTo: whole.centerYAnchor)])
    }

    // MARK: The page

    func webView(_: WKWebView, didCommit _: WKNavigation!) {
        late?.invalidate()
        guard window.contentView != web else { return }
        window.contentView = web
        window.makeFirstResponder(web)
    }

    func webView(_: WKWebView, didFailProvisionalNavigation _: WKNavigation!, withError error: Error) {
        // Later on it is only a download or a link that went elsewhere; the page is still there.
        if window.contentView != web { fail(t("The simulator did not start"), error.localizedDescription) }
    }

    func webViewWebContentProcessDidTerminate(_: WKWebView) { web.reload() }

    func webView(_: WKWebView, decidePolicyFor action: WKNavigationAction, decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let url = action.request.url else { return decisionHandler(.cancel) }
        if action.shouldPerformDownload { return decisionHandler(.download) }
        if ["http", "https", "mailto"].contains(url.scheme), url.host != page?.host || url.port != page?.port {
            // Only what somebody clicked: a page must not open the browser by itself.
            if action.navigationType == .linkActivated { NSWorkspace.shared.open(url) }
            return decisionHandler(.cancel)
        }
        decisionHandler(.allow)
    }

    func webView(_: WKWebView, decidePolicyFor response: WKNavigationResponse, decisionHandler: @escaping (WKNavigationResponsePolicy) -> Void) {
        decisionHandler(response.canShowMIMEType ? .allow : .download)
    }

    /// target="_blank" and window.open: there is one window, the rest is for the browser.
    func webView(_: WKWebView, createWebViewWith _: WKWebViewConfiguration, for action: WKNavigationAction, windowFeatures _: WKWindowFeatures) -> WKWebView? {
        if let url = action.request.url, ["http", "https", "mailto"].contains(url.scheme) { NSWorkspace.shared.open(url) }
        return nil
    }

    func webView(_: WKWebView, runOpenPanelWith wanted: WKOpenPanelParameters, initiatedByFrame _: WKFrameInfo, completionHandler: @escaping ([URL]?) -> Void) {
        let panel = NSOpenPanel()
        panel.allowsMultipleSelection = wanted.allowsMultipleSelection
        panel.canChooseDirectories = wanted.allowsDirectories
        panel.beginSheetModal(for: window) { completionHandler($0 == .OK ? panel.urls : nil) }
    }

    // MARK: Downloads

    func webView(_: WKWebView, navigationAction _: WKNavigationAction, didBecome download: WKDownload) { download.delegate = self }
    func webView(_: WKWebView, navigationResponse _: WKNavigationResponse, didBecome download: WKDownload) { download.delegate = self }

    func download(_: WKDownload, decideDestinationUsing _: URLResponse, suggestedFilename name: String, completionHandler: @escaping (URL?) -> Void) {
        let panel = NSSavePanel()
        panel.nameFieldStringValue = name
        panel.beginSheetModal(for: window) { answer in
            guard answer == .OK, let url = panel.url else { return completionHandler(nil) }
            // The panel has already asked about replacing; WebKit refuses a file that is there.
            try? FileManager.default.removeItem(at: url)
            completionHandler(url)
        }
    }

    func download(_: WKDownload, didFailWithError error: Error, resumeData _: Data?) {
        NSAlert(error: error).beginSheetModal(for: window)
    }
}

private extension NSColor {
    static let deep = NSColor(srgbRed: 0.051, green: 0.055, blue: 0.063, alpha: 1)
    static let amber = NSColor(srgbRed: 1, green: 0.71, blue: 0.28, alpha: 1)
}
