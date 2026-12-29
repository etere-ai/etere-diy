// Draws app/AppIcon.icns: a chip on brushed graphite whose face is the amber display of a radio.
//   swift app/icon.swift app/AppIcon.icns
import AppKit

func grey(_ white: CGFloat, _ alpha: CGFloat = 1) -> NSColor { NSColor(srgbRed: white, green: white * 1.01, blue: white * 1.04, alpha: alpha) }

func draw(_ side: Int) -> Data {
    let picture = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: side, pixelsHigh: side, bitsPerSample: 8, samplesPerPixel: 4,
                                   hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
    let context = NSGraphicsContext(bitmapImageRep: picture)!
    NSGraphicsContext.current = context
    let scale = CGFloat(side) / 1024
    context.cgContext.scaleBy(x: scale, y: scale)

    let plate = NSBezierPath(roundedRect: NSRect(x: 100, y: 100, width: 824, height: 824), xRadius: 185, yRadius: 185)
    NSGradient(colors: [grey(0.30), grey(0.17), grey(0.09)])!.draw(in: plate, angle: -90)
    context.saveGraphicsState()
    plate.addClip()
    // The same scratches at every size.
    var dice = Dice(seed: 14_074)
    for _ in 0..<1400 {
        let y = CGFloat.random(in: 100...924, using: &dice), x = CGFloat.random(in: -200...900, using: &dice)
        (Bool.random(using: &dice) ? NSColor.white : .black).withAlphaComponent(.random(in: 0.01...0.07, using: &dice)).setFill()
        NSRect(x: x, y: y, width: .random(in: 200...900, using: &dice), height: 2).fill(using: .sourceOver)
    }
    grey(1, 0.28).setStroke()
    plate.lineWidth = 8
    plate.stroke()
    context.restoreGraphicsState()

    // Legs.
    for n in 0..<4 {
        let along = 512 + (CGFloat(n) - 1.5) * 118 - 27
        for (rect, angle) in [(NSRect(x: along, y: 196, width: 54, height: 632), 0.0), (NSRect(x: 196, y: along, width: 632, height: 54), -90.0)] {
            NSGradient(colors: [grey(0.62), grey(0.92), grey(0.62)])!.draw(in: NSBezierPath(roundedRect: rect, xRadius: 12, yRadius: 12), angle: angle)
        }
    }
    let shadow = NSShadow()
    shadow.shadowColor = NSColor.black.withAlphaComponent(0.7)
    shadow.shadowBlurRadius = 40 * scale
    shadow.shadowOffset = NSSize(width: 0, height: -14 * scale)
    context.saveGraphicsState()
    shadow.set()
    grey(0.05).setFill()
    let body = NSBezierPath(roundedRect: NSRect(x: 256, y: 256, width: 512, height: 512), xRadius: 64, yRadius: 64)
    body.fill()
    context.restoreGraphicsState()

    let glass = NSBezierPath(roundedRect: NSRect(x: 296, y: 296, width: 432, height: 432), xRadius: 34, yRadius: 34)
    NSGradient(colors: [NSColor(srgbRed: 1, green: 0.80, blue: 0.47, alpha: 1), NSColor(srgbRed: 1, green: 0.67, blue: 0.24, alpha: 1),
                        NSColor(srgbRed: 0.90, green: 0.52, blue: 0.13, alpha: 1)])!.draw(in: glass, angle: -90)
    // A station in the middle of the band.
    NSColor(srgbRed: 0.13, green: 0.09, blue: 0.04, alpha: 1).setFill()
    for (n, height) in [70.0, 130, 290, 170, 90].enumerated() {
        NSRect(x: 340 + CGFloat(n) * 73, y: 352, width: 52, height: height).fill()
    }
    context.flushGraphics()
    return picture.representation(using: .png, properties: [:])!
}

struct Dice: RandomNumberGenerator {
    var seed: UInt64
    mutating func next() -> UInt64 {
        seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17
        return seed
    }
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
