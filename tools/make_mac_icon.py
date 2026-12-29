"""Generate the macOS app icon (Application.icns) for Space Fighter 3D."""

from pathlib import Path
import shutil
import struct
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
SOURCE_SHIP = ROOT / "docs" / "renders" / "vesper.png"
OUT_DIR = ROOT / "build" / "mac-icon"
ICON_PNG = OUT_DIR / "icon_1024.png"
ICONSET = OUT_DIR / "Application.iconset"
OUT_ICNS = ROOT / "unreal" / "SpaceFighter" / "Build" / "Mac" / "Application.icns"
OUT_ICO = ROOT / "unreal" / "SpaceFighter" / "Build" / "Windows" / "Application.ico"

SWIFT_SOURCE = r"""
import AppKit
import Foundation

let args = CommandLine.arguments
guard args.count == 3 else {
    fputs("Usage: render_icon <vesper.png> <out_1024.png>\n", stderr)
    exit(2)
}

let shipPath = args[1]
let outPath = args[2]
let size = 1024
let canvas = NSRect(x: 0, y: 0, width: size, height: size)

guard let rep = NSBitmapImageRep(
    bitmapDataPlanes: nil,
    pixelsWide: size,
    pixelsHigh: size,
    bitsPerSample: 8,
    samplesPerPixel: 4,
    hasAlpha: true,
    isPlanar: false,
    colorSpaceName: .deviceRGB,
    bytesPerRow: 0,
    bitsPerPixel: 0
) else {
    fputs("Could not allocate bitmap\n", stderr)
    exit(1)
}

NSGraphicsContext.saveGraphicsState()
guard let ctxObj = NSGraphicsContext(bitmapImageRep: rep) else {
    fputs("Could not create graphics context\n", stderr)
    exit(1)
}
NSGraphicsContext.current = ctxObj
let cg = ctxObj.cgContext
cg.interpolationQuality = .high
cg.setAllowsAntialiasing(true)
cg.setShouldAntialias(true)

// Clear transparent
cg.clear(canvas)

// Standard Apple HIG macOS squircle bounds: (100, 100, 824, 824), radius 185
let iconRect = NSRect(x: 100, y: 100, width: 824, height: 824)
let iconRadius: CGFloat = 185
let squircle = NSBezierPath(roundedRect: iconRect, xRadius: iconRadius, yRadius: iconRadius)

// Soft outer drop shadow
cg.saveGState()
cg.setShadow(offset: CGSize(width: 0, height: -18), blur: 34, color: NSColor(calibratedWhite: 0, alpha: 0.48).cgColor)
NSColor(calibratedRed: 0.04, green: 0.06, blue: 0.14, alpha: 1.0).setFill()
squircle.fill()
cg.restoreGState()

// Clip all interior artwork to the squircle
cg.saveGState()
squircle.addClip()

let colorSpace = CGColorSpaceCreateDeviceRGB()

// Deep-space indigo/navy radial gradient backdrop
if let bgGrad = CGGradient(
    colorsSpace: colorSpace,
    colors: [
        NSColor(calibratedRed: 0.10, green: 0.14, blue: 0.30, alpha: 1.0).cgColor,
        NSColor(calibratedRed: 0.04, green: 0.06, blue: 0.16, alpha: 1.0).cgColor,
        NSColor(calibratedRed: 0.015, green: 0.02, blue: 0.07, alpha: 1.0).cgColor,
    ] as CFArray,
    locations: [0.0, 0.58, 1.0]
) {
    cg.drawRadialGradient(
        bgGrad,
        startCenter: CGPoint(x: 420, y: 560),
        startRadius: 20,
        endCenter: CGPoint(x: 512, y: 512),
        endRadius: 610,
        options: [.drawsBeforeStartLocation, .drawsAfterEndLocation]
    )
}

// Subtle warm magenta/crimson nebula wisp behind the fighter
if let nebGrad = CGGradient(
    colorsSpace: colorSpace,
    colors: [
        NSColor(calibratedRed: 0.62, green: 0.12, blue: 0.32, alpha: 0.34).cgColor,
        NSColor(calibratedRed: 0.28, green: 0.08, blue: 0.36, alpha: 0.14).cgColor,
        NSColor(calibratedRed: 0.0, green: 0.0, blue: 0.0, alpha: 0.0).cgColor,
    ] as CFArray,
    locations: [0.0, 0.55, 1.0]
) {
    cg.drawRadialGradient(
        nebGrad,
        startCenter: CGPoint(x: 690, y: 690),
        startRadius: 0,
        endCenter: CGPoint(x: 690, y: 690),
        endRadius: 370,
        options: []
    )
}

// Deterministic crisp starfield (LCG)
var seed: UInt64 = 0x5A17_F107_2026_0001
func nextRand() -> CGFloat {
    seed = seed &* 6364136223846793005 &+ 1442695040888963407
    return CGFloat((seed >> 33) & 0x7FFF_FFFF) / CGFloat(0x7FFF_FFFF)
}

for i in 0..<130 {
    let sx = 105 + nextRand() * 814
    let sy = 105 + nextRand() * 814
    let r = (i < 12) ? (2.2 + nextRand() * 2.0) : (0.9 + nextRand() * 1.8)
    let alpha = 0.35 + nextRand() * 0.65
    let tint = nextRand()
    let color: NSColor
    if tint < 0.22 {
        color = NSColor(calibratedRed: 0.65, green: 0.90, blue: 1.0, alpha: alpha)
    } else if tint > 0.85 {
        color = NSColor(calibratedRed: 1.0, green: 0.90, blue: 0.72, alpha: alpha)
    } else {
        color = NSColor(calibratedWhite: 1.0, alpha: alpha)
    }
    if i < 12 {
        if let glow = CGGradient(
            colorsSpace: colorSpace,
            colors: [color.cgColor, color.withAlphaComponent(0).cgColor] as CFArray,
            locations: [0.0, 1.0]
        ) {
            cg.drawRadialGradient(
                glow,
                startCenter: CGPoint(x: sx, y: sy),
                startRadius: 0,
                endCenter: CGPoint(x: sx, y: sy),
                endRadius: r * 3.8,
                options: []
            )
        }
    }
    color.setFill()
    NSBezierPath(ovalIn: NSRect(x: sx - r, y: sy - r, width: r * 2, height: r * 2)).fill()
}

// Glowing teal-cyan Sirius Prime horizon arc at bottom-left
let planetCenter = CGPoint(x: 205, y: 15)
let planetRadius: CGFloat = 460
let planetRect = NSRect(
    x: planetCenter.x - planetRadius,
    y: planetCenter.y - planetRadius,
    width: planetRadius * 2,
    height: planetRadius * 2
)

// Outer atmospheric glow halo
if let atmoGrad = CGGradient(
    colorsSpace: colorSpace,
    colors: [
        NSColor(calibratedRed: 0.14, green: 0.88, blue: 1.0, alpha: 0.62).cgColor,
        NSColor(calibratedRed: 0.06, green: 0.56, blue: 0.92, alpha: 0.25).cgColor,
        NSColor(calibratedRed: 0.02, green: 0.22, blue: 0.55, alpha: 0.0).cgColor,
    ] as CFArray,
    locations: [0.0, 0.42, 1.0]
) {
    cg.drawRadialGradient(
        atmoGrad,
        startCenter: planetCenter,
        startRadius: planetRadius - 6,
        endCenter: planetCenter,
        endRadius: planetRadius + 135,
        options: []
    )
}

// Planet disc
cg.saveGState()
let planetPath = NSBezierPath(ovalIn: planetRect)
planetPath.addClip()
if let pGrad = CGGradient(
    colorsSpace: colorSpace,
    colors: [
        NSColor(calibratedRed: 0.32, green: 0.94, blue: 1.0, alpha: 1.0).cgColor,
        NSColor(calibratedRed: 0.08, green: 0.48, blue: 0.72, alpha: 1.0).cgColor,
        NSColor(calibratedRed: 0.02, green: 0.14, blue: 0.32, alpha: 1.0).cgColor,
        NSColor(calibratedRed: 0.01, green: 0.05, blue: 0.14, alpha: 1.0).cgColor,
    ] as CFArray,
    locations: [0.0, 0.28, 0.68, 1.0]
) {
    cg.drawRadialGradient(
        pGrad,
        startCenter: CGPoint(x: planetCenter.x + 170, y: planetCenter.y + 390),
        startRadius: 20,
        endCenter: planetCenter,
        endRadius: planetRadius + 110,
        options: [.drawsBeforeStartLocation, .drawsAfterEndLocation]
    )
}
cg.restoreGState()

// Crisp rim highlight line along Sirius Prime limb
cg.saveGState()
cg.setShadow(offset: .zero, blur: 18, color: NSColor(calibratedRed: 0.35, green: 0.96, blue: 1.0, alpha: 0.95).cgColor)
NSColor(calibratedRed: 0.56, green: 0.98, blue: 1.0, alpha: 0.92).setStroke()
planetPath.lineWidth = 4.5
planetPath.stroke()
cg.restoreGState()

// Engine plasma glow bloom behind KFS Vengeance
if let thrGrad = CGGradient(
    colorsSpace: colorSpace,
    colors: [
        NSColor(calibratedRed: 0.22, green: 0.96, blue: 1.0, alpha: 0.48).cgColor,
        NSColor(calibratedRed: 0.14, green: 0.68, blue: 1.0, alpha: 0.16).cgColor,
        NSColor(calibratedRed: 0.0, green: 0.0, blue: 0.0, alpha: 0.0).cgColor,
    ] as CFArray,
    locations: [0.0, 0.45, 1.0]
) {
    cg.drawRadialGradient(
        thrGrad,
        startCenter: CGPoint(x: 280, y: 580),
        startRadius: 0,
        endCenter: CGPoint(x: 280, y: 580),
        endRadius: 210,
        options: []
    )
}

// KFS Vengeance (vesper.png) centered hero-sized with soft shadow
guard let shipImage = NSImage(contentsOfFile: shipPath) else {
    fputs("Could not load ship image at \(shipPath)\n", stderr)
    exit(1)
}
let srcSize = shipImage.size
let targetW: CGFloat = 760
let targetH = targetW * (srcSize.height / max(srcSize.width, 1))
let shipRect = NSRect(
    x: (CGFloat(size) - targetW) * 0.5 + 14,
    y: (CGFloat(size) - targetH) * 0.5 + 24,
    width: targetW,
    height: targetH
)

cg.saveGState()
cg.translateBy(x: shipRect.midX, y: shipRect.midY)
cg.rotate(by: 0.10) // slight heroic climb angle
let drawRect = NSRect(x: -targetW * 0.5, y: -targetH * 0.5, width: targetW, height: targetH)
cg.setShadow(offset: CGSize(width: 0, height: -20), blur: 32, color: NSColor(calibratedWhite: 0, alpha: 0.68).cgColor)
shipImage.draw(in: drawRect, from: .zero, operation: .sourceOver, fraction: 1.0)
cg.restoreGState()

// Subtle inner glass rim highlight
let innerRect = iconRect.insetBy(dx: 3.5, dy: 3.5)
let innerPath = NSBezierPath(roundedRect: innerRect, xRadius: iconRadius - 3.5, yRadius: iconRadius - 3.5)
if let rimGrad = CGGradient(
    colorsSpace: colorSpace,
    colors: [
        NSColor(calibratedWhite: 1.0, alpha: 0.42).cgColor,
        NSColor(calibratedRed: 0.55, green: 0.85, blue: 1.0, alpha: 0.14).cgColor,
        NSColor(calibratedRed: 0.25, green: 0.80, blue: 1.0, alpha: 0.28).cgColor,
    ] as CFArray,
    locations: [0.0, 0.5, 1.0]
) {
    cg.saveGState()
    cg.addPath(innerPath.cgPath)
    cg.setLineWidth(4.0)
    cg.replacePathWithStrokedPath()
    cg.clip()
    cg.drawLinearGradient(
        rimGrad,
        start: CGPoint(x: 512, y: 924),
        end: CGPoint(x: 512, y: 100),
        options: []
    )
    cg.restoreGState()
}

// Crisp subtle dark outer border inside squircle edge
NSColor(calibratedWhite: 1.0, alpha: 0.16).setStroke()
squircle.lineWidth = 2.0
squircle.stroke()

cg.restoreGState() // unclip squircle
NSGraphicsContext.restoreGraphicsState()

guard let pngData = rep.representation(using: .png, properties: [:]) else {
    fputs("Could not encode PNG\n", stderr)
    exit(1)
}
try pngData.write(to: URL(fileURLWithPath: outPath))
print("Rendered \(outPath)")
"""


def write_ico(png_entries, out_path: Path):
    """Write a multi-resolution PNG-in-ICO file (sizes 16..256) using only stdlib."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    header = struct.pack("<HHH", 0, 1, len(png_entries))
    offset = 6 + 16 * len(png_entries)
    dir_entries = bytearray()
    payload = bytearray()
    for px, png_bytes in png_entries:
        dim = 0 if px >= 256 else px
        dir_entries.extend(struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(png_bytes), offset))
        payload.extend(png_bytes)
        offset += len(png_bytes)
    out_path.write_bytes(header + bytes(dir_entries) + bytes(payload))


def main():
    if not SOURCE_SHIP.exists():
        raise FileNotFoundError(f"Missing ship render: {SOURCE_SHIP}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_ICNS.parent.mkdir(parents=True, exist_ok=True)
    if ICONSET.exists():
        shutil.rmtree(ICONSET)
    ICONSET.mkdir(parents=True, exist_ok=True)

    with tempfile.NamedTemporaryFile("w", suffix=".swift", delete=False, encoding="utf-8") as fh:
        fh.write(SWIFT_SOURCE)
        swift_path = Path(fh.name)

    try:
        subprocess.run(
            ["swift", str(swift_path), str(SOURCE_SHIP), str(ICON_PNG)],
            check=True,
        )
    finally:
        swift_path.unlink(missing_ok=True)

    sizes = [
        ("icon_16x16.png", 16),
        ("icon_16x16@2x.png", 32),
        ("icon_32x32.png", 32),
        ("icon_32x32@2x.png", 64),
        ("icon_128x128.png", 128),
        ("icon_128x128@2x.png", 256),
        ("icon_256x256.png", 256),
        ("icon_256x256@2x.png", 512),
        ("icon_512x512.png", 512),
        ("icon_512x512@2x.png", 1024),
    ]
    for filename, px in sizes:
        dest = ICONSET / filename
        if px == 1024:
            shutil.copy2(ICON_PNG, dest)
        else:
            subprocess.run(
                ["sips", "-z", str(px), str(px), str(ICON_PNG), "--out", str(dest)],
                check=True,
                stdout=subprocess.DEVNULL,
            )

    subprocess.run(
        ["iconutil", "-c", "icns", str(ICONSET), "-o", str(OUT_ICNS)],
        check=True,
    )
    print(f"Wrote {OUT_ICNS} ({OUT_ICNS.stat().st_size} bytes)")

    ico_48 = OUT_DIR / "icon_48.png"
    subprocess.run(
        ["sips", "-z", "48", "48", str(ICON_PNG), "--out", str(ico_48)],
        check=True,
        stdout=subprocess.DEVNULL,
    )
    ico_sources = [
        (16, ICONSET / "icon_16x16.png"),
        (32, ICONSET / "icon_32x32.png"),
        (48, ico_48),
        (64, ICONSET / "icon_32x32@2x.png"),
        (128, ICONSET / "icon_128x128.png"),
        (256, ICONSET / "icon_256x256.png"),
    ]
    ico_entries = [(px, p.read_bytes()) for px, p in ico_sources]
    write_ico(ico_entries, OUT_ICO)
    print(f"Wrote {OUT_ICO} ({OUT_ICO.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
