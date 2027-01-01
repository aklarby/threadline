import AppKit
import SwiftUI

let image = NSImage(contentsOfFile: "threadline/static/icon.png")!
let folder = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: true)
for size in [16, 32, 128, 256, 512] {
    for scale in 1...2 {
        let px = size * scale
        let bitmap = NSBitmapImageRep(
            bitmapDataPlanes: nil, pixelsWide: px, pixelsHigh: px,
            bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
            colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
        NSGraphicsContext.saveGraphicsState()
        let context = NSGraphicsContext(bitmapImageRep: bitmap)!
        NSGraphicsContext.current = context
        let box = CGRect(x: 0, y: 0, width: px, height: px)
        // Clip the full-bleed artwork at the target resolution. Only this path
        // defines the silhouette, so downsampling never blends in a pale matte.
        let margin = (box.width * 0.08).rounded()
        let tile = box.insetBy(dx: margin, dy: margin)
        let mask = RoundedRectangle(cornerRadius: tile.width * 0.225, style: .continuous)
        context.cgContext.clear(box)
        context.cgContext.addPath(mask.path(in: tile).cgPath)
        context.cgContext.clip()
        context.imageInterpolation = .high
        image.draw(in: box)
        NSGraphicsContext.restoreGraphicsState()
        let file = "icon_\(size)x\(size)" + (scale == 2 ? "@2x" : "") + ".png"
        try bitmap.representation(using: .png, properties: [:])!.write(to: folder.appendingPathComponent(file))
    }
}
