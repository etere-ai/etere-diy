// What simulator/zbitx.mjs draws on its display, as a picture for render.py: swift hardware/zbitx/face.swift <out.png>
import AppKit
import WebKit

let here = URL(filePath: #filePath).deletingLastPathComponent().appending(path: "../..").standardized
func text(_ path: String) -> String { try! String(contentsOf: here.appending(path: path), encoding: .utf8) }
func plain(_ code: String) -> String {
    code.split(separator: "\n", omittingEmptySubsequences: false).filter { !$0.hasPrefix("import ") }
        .map { $0.hasPrefix("export ") ? $0.dropFirst(7) : $0 }.joined(separator: "\n")
}
let font = try! Data(contentsOf: here.appending(path: "simulator/fonts/BarlowCondensed-SemiBold.ttf")).base64EncodedString()
let air = CommandLine.arguments.count > 2 ? CommandLine.arguments[2] : "simulator/air.mjs"
let page = """
<style>@font-face{font-family:"Barlow Condensed";src:url(data:font/ttf;base64,\(font))}</style><p style="font-family:'Barlow Condensed'">.</p>
<script type="module">
const { Band } = (() => { \(plain(text(air))); return { Band }; })();
\(plain(text("simulator/zbitx.mjs")))
await document.fonts.load('600 20px "Barlow Condensed"');
let now = 1798800000000;
const radio = new ZBitx({ now: () => now });
const big = 3, face = new OffscreenCanvas(WIDE * big, HIGH * big), trail = new OffscreenCanvas(WIDE, 100), g = face.getContext('2d');
trail.getContext('2d').fillRect(0, 0, WIDE, 100);
g.scale(big, big);
for (let i = 0; i < 60; i++) { now += 100; radio.tick(); paint(g, radio, trail); }
const reader = new FileReader();
reader.onload = () => webkit.messageHandlers.done.postMessage(reader.result.split(',')[1]);
reader.readAsDataURL(await face.convertToBlob());
</script>
"""

final class Out: NSObject, WKScriptMessageHandler {
    func userContentController(_ c: WKUserContentController, didReceive m: WKScriptMessage) {
        try! Data(base64Encoded: m.body as! String)!.write(to: URL(filePath: CommandLine.arguments[1]))
        exit(0)
    }
}
let set = WKWebViewConfiguration()
set.userContentController.add(Out(), name: "done")
let web = WKWebView(frame: .init(x: 0, y: 0, width: 100, height: 100), configuration: set)
web.loadHTMLString(page, baseURL: nil)
DispatchQueue.main.asyncAfter(deadline: .now() + 30) { print("no picture in 30 s"); exit(1) }
NSApplication.shared.setActivationPolicy(.prohibited)
NSApplication.shared.run()
