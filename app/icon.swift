// Draws app/AppIcon.icns: a green circuit board with its tracks, and on the chip a wave: nothing like the knob of Etere Studio, beside it in the Dock.
//   swift app/icon.swift app/AppIcon.icns
import AppKit

func colour(_ hex: Int, _ alpha: CGFloat = 1) -> NSColor { NSColor(srgbRed: CGFloat(hex >> 16) / 255, green: CGFloat(hex >> 8 & 255) / 255, blue: CGFloat(hex & 255) / 255, alpha: alpha) }

func draw(_ side: Int) -> Data {
    let picture = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: side, pixelsHigh: side, bitsPerSample: 8, samplesPerPixel: 4,
                                   hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
    let context = NSGraphicsContext(bitmapImageRep: picture)!
    NSGraphicsContext.current = context
    let scale = CGFloat(side) / 1024
    context.cgContext.scaleBy(x: scale, y: scale)

    let plate = NSBezierPath(roundedRect: NSRect(x: 100, y: 100, width: 824, height: 824), xRadius: 185, yRadius: 185)
    NSGradient(colors: [colour(0x2fbf8a), colour(0x0f8a63), colour(0x065040)])!.draw(in: plate, angle: -90)
    context.saveGraphicsState()
    plate.addClip()
    // Four tracks leave each side of the chip, and those at the ends bend away to a gold pad. One quarter, turned four times.
    for quarter in 0..<4 {
        context.saveGraphicsState()
        let turn = NSAffineTransform()
        turn.translateX(by: 512, yBy: 512); turn.rotate(byDegrees: CGFloat(quarter) * 90); turn.translateX(by: -512, yBy: -512)
        turn.concat()
        for n in 0..<4 {
            let x = 512 + (CGFloat(n) - 1.5) * 112, away: CGFloat = [-76, 0, 0, 76][n], end: CGFloat = [838, 872, 872, 838][n]
            let track = NSBezierPath()
            track.move(to: NSPoint(x: x, y: 700)); track.line(to: NSPoint(x: x, y: 784)); track.line(to: NSPoint(x: x + away, y: end))
            track.lineWidth = 26; track.lineCapStyle = .round; track.lineJoinStyle = .round
            colour(0x7ff0bf, 0.55).setStroke(); track.stroke()
            let pad = NSBezierPath(ovalIn: NSRect(x: x + away - 30, y: end - 30, width: 60, height: 60))
            NSGradient(colors: [colour(0xffe6a3), colour(0xe0a93a)])!.draw(in: pad, angle: -90)
            colour(0x065040).setFill(); NSBezierPath(ovalIn: NSRect(x: x + away - 12, y: end - 12, width: 24, height: 24)).fill()
            NSGradient(colors: [colour(0xfff0c8), colour(0xdca238)])!.draw(in: NSBezierPath(roundedRect: NSRect(x: x - 26, y: 700, width: 52, height: 62), xRadius: 10, yRadius: 10), angle: -90)
        }
        context.restoreGraphicsState()
    }
    colour(0xffffff, 0.35).setStroke()
    plate.lineWidth = 8
    plate.stroke()
    context.restoreGraphicsState()

    let shadow = NSShadow()
    shadow.shadowColor = NSColor.black.withAlphaComponent(0.6)
    shadow.shadowBlurRadius = 44 * scale
    shadow.shadowOffset = NSSize(width: 0, height: -16 * scale)
    context.saveGraphicsState()
    shadow.set()
    let body = NSBezierPath(roundedRect: NSRect(x: 280, y: 280, width: 464, height: 464), xRadius: 58, yRadius: 58)
    colour(0x101416).setFill()
    body.fill()
    context.restoreGraphicsState()
    NSGradient(colors: [colour(0x2c3438), colour(0x0b0e10)])!.draw(in: body, angle: -90)

    // The wave, as on a scope: what the simulator shows is alive, and is not there.
    let wave = NSBezierPath()
    for step in 0...120 {
        let t = CGFloat(step) / 120, point = NSPoint(x: 332 + t * 360, y: 512 + sin(t * .pi * 4) * 128 * sin(t * .pi))
        if step == 0 { wave.move(to: point) } else { wave.line(to: point) }
    }
    wave.lineCapStyle = .round; wave.lineJoinStyle = .round
    context.saveGraphicsState()
    let glow = NSShadow()
    glow.shadowColor = colour(0x5dffc0); glow.shadowBlurRadius = 46 * scale
    glow.set()
    wave.lineWidth = 40; colour(0xd6fff0).setStroke(); wave.stroke()
    context.restoreGraphicsState()
    context.flushGraphics()
    return picture.representation(using: .png, properties: [:])!
}

let set = FileManager.default.temporaryDirectory.appending(path: "AppIcon-\(UUID().uuidString).iconset")
try FileManager.default.createDirectory(at: set, withIntermediateDirectories: true)
for side in [16, 32, 128, 256, 512] {
    try draw(side).write(to: set.appending(path: "icon_\(side)x\(side).png"))
    try draw(side * 2).write(to: set.appending(path: "icon_\(side)x\(side)@2x.png"))
}
let iconutil = try Process.run(URL(filePath: "/usr/bin/iconutil"), arguments: ["-c", "icns", set.path, "-o", CommandLine.arguments[1]])
iconutil.waitUntilExit()
try FileManager.default.removeItem(at: set)
