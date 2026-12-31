"""Generate seamless equirectangular planet & moon textures using 3D spherical FBM noise via Swift."""

from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "build" / "planet_sketches"

SWIFT_SOURCE = r"""
import AppKit
import Foundation

let outDir = URL(fileURLWithPath: CommandLine.arguments[1])

@inline(__always)
func hash3(_ x: Int, _ y: Int, _ z: Int, _ seed: Int) -> Float {
    var n = x &* 374761393 &+ y &* 668265263 &+ z &* 2147483647 &+ seed &* 1274126177
    n = (n ^ (n >> 13)) &* 1274126177
    n = n ^ (n >> 16)
    return Float(n & 0x7FFFFFFF) / Float(0x7FFFFFFF)
}

@inline(__always)
func smooth(_ t: Float) -> Float { return t * t * (3.0 - 2.0 * t) }

@inline(__always)
func lerp(_ a: Float, _ b: Float, _ t: Float) -> Float { return a + (b - a) * t }

func valueNoise3(_ x: Float, _ y: Float, _ z: Float, _ seed: Int) -> Float {
    let xi = Int(floor(x))
    let yi = Int(floor(y))
    let zi = Int(floor(z))
    let xf = smooth(x - Float(xi))
    let yf = smooth(y - Float(yi))
    let zf = smooth(z - Float(zi))

    let c000 = hash3(xi, yi, zi, seed)
    let c100 = hash3(xi + 1, yi, zi, seed)
    let c010 = hash3(xi, yi + 1, zi, seed)
    let c110 = hash3(xi + 1, yi + 1, zi, seed)
    let c001 = hash3(xi, yi, zi + 1, seed)
    let c101 = hash3(xi + 1, yi, zi + 1, seed)
    let c011 = hash3(xi, yi + 1, zi + 1, seed)
    let c111 = hash3(xi + 1, yi + 1, zi + 1, seed)

    let x00 = lerp(c000, c100, xf)
    let x10 = lerp(c010, c110, xf)
    let x01 = lerp(c001, c101, xf)
    let x11 = lerp(c011, c111, xf)
    let y0 = lerp(x00, x10, yf)
    let y1 = lerp(x01, x11, yf)
    return lerp(y0, y1, zf)
}

func fbm(_ x: Float, _ y: Float, _ z: Float, _ octaves: Int, _ seed: Int) -> Float {
    var sum: Float = 0.0
    var amp: Float = 0.5
    var freq: Float = 1.0
    var norm: Float = 0.0
    for i in 0..<octaves {
        sum += amp * valueNoise3(x * freq, y * freq, z * freq, seed + i * 31)
        norm += amp
        freq *= 2.04
        amp *= 0.5
    }
    return sum / norm
}

@inline(__always)
func clamp01(_ v: Float) -> Float { return min(1.0, max(0.0, v)) }

@inline(__always)
func toByte(_ v: Float) -> UInt8 { return UInt8(clamp01(v) * 255.0 + 0.5) }

func saveRGBA(width: Int, height: Int, pixels: [UInt8], url: URL) throws {
    let colorSpace = CGColorSpaceCreateDeviceRGB()
    let data = Data(pixels)
    guard let provider = CGDataProvider(data: data as CFData),
          let cgImg = CGImage(
              width: width,
              height: height,
              bitsPerComponent: 8,
              bitsPerPixel: 32,
              bytesPerRow: width * 4,
              space: colorSpace,
              bitmapInfo: CGBitmapInfo(rawValue: CGImageAlphaInfo.premultipliedLast.rawValue),
              provider: provider,
              decode: nil,
              shouldInterpolate: true,
              intent: .defaultIntent
          ) else {
        fatalError("Failed to create CGImage")
    }
    let rep = NSBitmapImageRep(cgImage: cgImg)
    guard let png = rep.representation(using: .png, properties: [:]) else {
        fatalError("Failed to encode PNG")
    }
    try png.write(to: url)
    print("Wrote \(url.lastPathComponent) (\(width)x\(height))")
}

func renderEquirect(name: String, width W: Int, height H: Int, shader: (Float, Float, Float, Float) -> (Float, Float, Float)) throws {
    var px = [UInt8](repeating: 255, count: W * H * 4)
    for py in 0..<H {
        let v = (Float(py) + 0.5) / Float(H)
        let lat = (v - 0.5) * Float.pi
        let cosLat = cos(lat)
        let sinLat = sin(lat)
        for pxIdx in 0..<W {
            let u = (Float(pxIdx) + 0.5) / Float(W)
            let lon = u * 2.0 * Float.pi
            let (r, g, b) = shader(cosLat * cos(lon), cosLat * sin(lon), sinLat, abs(sinLat))
            let i = (py * W + pxIdx) * 4
            px[i] = toByte(r)
            px[i + 1] = toByte(g)
            px[i + 2] = toByte(b)
            px[i + 3] = 255
        }
    }
    try saveRGBA(width: W, height: H, pixels: px, url: outDir.appendingPathComponent(name))
}

// 1 & 2. Sirius Prime Color & Clouds (2048x1024)
do {
    let W = 2048, H = 1024
    var colorPx = [UInt8](repeating: 255, count: W * H * 4)
    var cloudPx = [UInt8](repeating: 255, count: W * H * 4)
    for py in 0..<H {
        let v = (Float(py) + 0.5) / Float(H)
        let lat = (v - 0.5) * Float.pi
        let cosLat = cos(lat), sinLat = sin(lat), absLat = abs(sinLat)
        for px in 0..<W {
            let u = (Float(px) + 0.5) / Float(W)
            let lon = u * 2.0 * Float.pi
            let sx = cosLat * cos(lon), sy = cosLat * sin(lon), sz = sinLat

            let wx = fbm(sx * 1.9 + 1.3, sy * 1.9, sz * 1.9, 3, 11) - 0.5
            let wy = fbm(sx * 1.9, sy * 1.9 + 2.7, sz * 1.9, 3, 23) - 0.5
            let elev = fbm((sx + wx * 0.45) * 2.45, (sy + wy * 0.45) * 2.45, sz * 2.45, 5, 41)
            let ridge = fbm(sx * 7.2, sy * 7.2, sz * 7.2, 4, 73)

            var r: Float = 0, g: Float = 0, b: Float = 0
            let seaLevel: Float = 0.505
            if elev < seaLevel {
                let t = clamp01(elev / seaLevel), shelf = pow(t, 4.0)
                r = lerp(0.020, 0.055, t) + shelf * 0.03
                g = lerp(0.115, 0.295, t) + shelf * 0.14
                b = lerp(0.240, 0.435, t) + shelf * 0.16
            } else {
                let h = clamp01((elev - seaLevel) / (1.0 - seaLevel))
                let lm = clamp01(h * 1.8 + (ridge - 0.45) * 0.65)
                if lm < 0.45 {
                    let t = lm / 0.45
                    r = lerp(0.42, 0.68, t); g = lerp(0.095, 0.21, t); b = lerp(0.082, 0.13, t)
                } else {
                    let t = clamp01((lm - 0.45) / 0.55)
                    r = lerp(0.68, 0.85, t); g = lerp(0.21, 0.48, t); b = lerp(0.13, 0.23, t)
                }
                if h < 0.16 && ridge > 0.66 {
                    let city = clamp01((ridge - 0.66) * 5.0)
                    r = lerp(r, 0.86, city * 0.55); g = lerp(g, 0.94, city * 0.55); b = lerp(b, 0.82, city * 0.55)
                }
            }
            let iceLine = 0.80 + (ridge - 0.5) * 0.14
            if absLat > iceLine {
                let t = smooth(clamp01((absLat - iceLine) / 0.11))
                r = lerp(r, 0.72, t); g = lerp(g, 0.91, t); b = lerp(b, 0.98, t)
            }
            let idx = (py * W + px) * 4
            colorPx[idx] = toByte(r); colorPx[idx + 1] = toByte(g); colorPx[idx + 2] = toByte(b); colorPx[idx + 3] = 255

            let swirl = fbm(sx * 2.2, sy * 2.2, sz * 4.8, 4, 137)
            let band = 0.5 + 0.5 * sin((sz * 8.5 + (swirl - 0.5) * 3.4) * Float.pi)
            let wisp = fbm(sx * 4.6 + swirl * 0.8, sy * 4.6 - swirl * 0.6, sz * 5.4, 4, 191)
            let cb = toByte(clamp01((wisp * 0.72 + band * 0.38 - 0.50) * 2.55))
            cloudPx[idx] = cb; cloudPx[idx + 1] = cb; cloudPx[idx + 2] = cb; cloudPx[idx + 3] = 255
        }
    }
    try saveRGBA(width: W, height: H, pixels: colorPx, url: outDir.appendingPathComponent("T_SiriusPrime_Color.png"))
    try saveRGBA(width: W, height: H, pixels: cloudPx, url: outDir.appendingPathComponent("T_SiriusPrime_Clouds.png"))
}

// 3. Tarymar (Mission 6): lush emerald-jade oceans, golden-amber & violet-ochre continents, cyan polar caps
try renderEquirect(name: "T_Tarymar_Color.png", width: 2048, height: 1024) { sx, sy, sz, absLat in
    let wx = fbm(sx * 2.1 + 3.4, sy * 2.1, sz * 2.1, 3, 401) - 0.5
    let wy = fbm(sx * 2.1, sy * 2.1 + 1.8, sz * 2.1, 3, 419) - 0.5
    let elev = fbm((sx + wx * 0.5) * 2.5, (sy + wy * 0.5) * 2.5, sz * 2.5, 5, 433)
    let ridge = fbm(sx * 6.8, sy * 6.8, sz * 6.8, 4, 457)
    var r: Float, g: Float, b: Float
    let sea: Float = 0.52
    if elev < sea {
        let t = clamp01(elev / sea), shelf = pow(t, 4.0)
        r = lerp(0.015, 0.045, t) + shelf * 0.04
        g = lerp(0.16, 0.42, t) + shelf * 0.16
        b = lerp(0.15, 0.34, t) + shelf * 0.12
    } else {
        let h = clamp01((elev - sea) / (1.0 - sea))
        let lm = clamp01(h * 1.65 + (ridge - 0.45) * 0.65)
        if lm < 0.48 {
            let t = lm / 0.48
            r = lerp(0.36, 0.72, t); g = lerp(0.24, 0.52, t); b = lerp(0.32, 0.22, t)
        } else {
            let t = clamp01((lm - 0.48) / 0.52)
            r = lerp(0.72, 0.90, t); g = lerp(0.52, 0.72, t); b = lerp(0.22, 0.28, t)
        }
    }
    let ice = 0.82 + (ridge - 0.5) * 0.12
    if absLat > ice {
        let t = smooth(clamp01((absLat - ice) / 0.10))
        r = lerp(r, 0.70, t); g = lerp(g, 0.94, t); b = lerp(b, 0.96, t)
    }
    return (r, g, b)
}

// 4. Centauri (Mission 7): deep turquoise-cobalt gas giant bands with golden-amber storm ovals
try renderEquirect(name: "T_Centauri_Color.png", width: 2048, height: 1024) { sx, sy, sz, _ in
    let swirl = fbm(sx * 2.4, sy * 2.4, sz * 6.0, 4, 503) - 0.5
    let zWarped = sz + swirl * 0.16
    let b1 = 0.5 + 0.5 * sin(zWarped * 14.0)
    let b2 = 0.5 + 0.5 * sin(zWarped * 29.0 + swirl * 4.5)
    let bandMix = clamp01(b1 * 0.65 + b2 * 0.35)
    var r = lerp(0.03, 0.14, bandMix)
    var g = lerp(0.16, 0.52, bandMix)
    var b = lerp(0.36, 0.72, bandMix)
    // Golden-amber storm bands & oval vortex
    let stormZone = exp(-pow((sz - 0.18) * 5.2, 2.0))
    let stormNoise = fbm(sx * 3.8 + swirl * 1.4, sy * 3.8, sz * 5.5, 4, 541)
    let oval = max(0.0, 1.0 - sqrt(pow((sx - 0.55) * 3.8, 2.0) + pow((sy - 0.35) * 3.8, 2.0) + pow((sz - 0.18) * 9.0, 2.0)))
    let gold = clamp01(oval * 1.3 + stormZone * max(0.0, stormNoise - 0.52) * 1.9)
    r = lerp(r, 0.90, gold * 0.85)
    g = lerp(g, 0.68, gold * 0.85)
    b = lerp(b, 0.28, gold * 0.85)
    return (r, g, b)
}

// 5. Saturn (Mission 8): iconic creamy butterscotch / ochre / pale-gold latitudinal bands
try renderEquirect(name: "T_Saturn_Color.png", width: 2048, height: 1024) { sx, sy, sz, absLat in
    let turb = fbm(sx * 2.6, sy * 2.6, sz * 9.0, 4, 607) - 0.5
    let zw = sz + turb * 0.055
    let b1 = 0.5 + 0.5 * sin(zw * 18.0)
    let b2 = 0.5 + 0.5 * sin(zw * 42.0 + 1.1)
    let b3 = 0.5 + 0.5 * cos(zw * 7.5)
    let t = clamp01(b1 * 0.45 + b2 * 0.22 + b3 * 0.33)
    var r = lerp(0.56, 0.90, t)
    var g = lerp(0.45, 0.80, t)
    var b = lerp(0.28, 0.58, t)
    // Cooler olive-taupe polar hexagon hue
    if absLat > 0.72 {
        let pt = smooth(clamp01((absLat - 0.72) / 0.24))
        r = lerp(r, 0.46, pt * 0.65)
        g = lerp(g, 0.49, pt * 0.65)
        b = lerp(b, 0.42, pt * 0.65)
    }
    return (r, g, b)
}

// 6. Mars (Mission 9): dusty rust-ochre highlands, dark basaltic maria, equatorial canyon scar, white polar caps
try renderEquirect(name: "T_Mars_Color.png", width: 2048, height: 1024) { sx, sy, sz, absLat in
    let base = fbm(sx * 2.7, sy * 2.7, sz * 2.7, 5, 709)
    let fine = fbm(sx * 8.5, sy * 8.5, sz * 8.5, 4, 733)
    let maria = fbm(sx * 1.9 + 1.6, sy * 1.9, sz * 1.9, 3, 757)
    var r = lerp(0.48, 0.80, base) + (fine - 0.5) * 0.14
    var g = lerp(0.21, 0.42, base) + (fine - 0.5) * 0.08
    var b = lerp(0.11, 0.22, base) + (fine - 0.5) * 0.05
    if maria < 0.46 {
        let mt = smooth(clamp01((0.46 - maria) / 0.16))
        r = lerp(r, 0.26, mt * 0.78); g = lerp(g, 0.12, mt * 0.78); b = lerp(b, 0.08, mt * 0.78)
    }
    // Valles Marineris-style equatorial canyon scar
    let canyon = exp(-pow((sz + 0.10 + (fine - 0.5) * 0.05) * 32.0, 2.0)) * clamp01(1.0 - abs(sx - 0.45) * 2.6)
    r = lerp(r, 0.16, canyon * 0.75); g = lerp(g, 0.07, canyon * 0.75); b = lerp(b, 0.05, canyon * 0.75)
    let ice = 0.86 + (fine - 0.5) * 0.09
    if absLat > ice {
        let t = smooth(clamp01((absLat - ice) / 0.08))
        r = lerp(r, 0.92, t); g = lerp(g, 0.90, t); b = lerp(b, 0.88, t)
    }
    return (r, g, b)
}

// 7. Earth (Mission 10): iconic royal-blue oceans, emerald-green / desert / mountain continents, white polar caps
try renderEquirect(name: "T_Earth_Color.png", width: 2048, height: 1024) { sx, sy, sz, absLat in
    let wx = fbm(sx * 2.0 + 2.2, sy * 2.0, sz * 2.0, 3, 809) - 0.5
    let wy = fbm(sx * 2.0, sy * 2.0 + 3.1, sz * 2.0, 3, 823) - 0.5
    let elev = fbm((sx + wx * 0.45) * 2.35, (sy + wy * 0.45) * 2.35, sz * 2.35, 5, 839)
    let detail = fbm(sx * 7.6, sy * 7.6, sz * 7.6, 4, 857)
    var r: Float, g: Float, b: Float
    let sea: Float = 0.53
    if elev < sea {
        let t = clamp01(elev / sea), shelf = pow(t, 4.5)
        r = lerp(0.015, 0.038, t) + shelf * 0.04
        g = lerp(0.085, 0.24, t) + shelf * 0.16
        b = lerp(0.28, 0.56, t) + shelf * 0.14
    } else {
        let h = clamp01((elev - sea) / (1.0 - sea))
        let desertBand = exp(-pow((absLat - 0.32) * 5.0, 2.0)) * clamp01(detail * 1.4 - 0.2)
        // Lush emerald-green base
        r = lerp(0.10, 0.26, h)
        g = lerp(0.32, 0.46, h)
        b = lerp(0.10, 0.16, h)
        // Warm desert belt
        r = lerp(r, 0.72, desertBand * 0.75)
        g = lerp(g, 0.60, desertBand * 0.75)
        b = lerp(b, 0.36, desertBand * 0.75)
        // High mountain brown & snow peaks
        if h > 0.48 {
            let mt = clamp01((h - 0.48) / 0.35)
            r = lerp(r, 0.42, mt); g = lerp(g, 0.36, mt); b = lerp(b, 0.30, mt)
        }
        if h > 0.76 {
            let st = clamp01((h - 0.76) / 0.18)
            r = lerp(r, 0.90, st); g = lerp(g, 0.93, st); b = lerp(b, 0.96, st)
        }
    }
    let ice = 0.81 + (detail - 0.5) * 0.11
    if absLat > ice {
        let t = smooth(clamp01((absLat - ice) / 0.09))
        r = lerp(r, 0.90, t); g = lerp(g, 0.94, t); b = lerp(b, 0.98, t)
    }
    return (r, g, b)
}

// 8. Lunar Moon Texture (1024x512) with maria basins and ~45 impact craters
do {
    let W = 1024, H = 512
    var moonPx = [UInt8](repeating: 255, count: W * H * 4)
    struct Crater { let x: Float; let y: Float; let z: Float; let r: Float; let depth: Float }
    var craters = [Crater]()
    var seed: UInt64 = 0x1A2B_3C4D_5E6F_7788
    func rng() -> Float {
        seed = seed &* 6364136223846793005 &+ 1442695040888963407
        return Float((seed >> 33) & 0x7FFFFFFF) / Float(0x7FFFFFFF)
    }
    for i in 0..<45 {
        let theta = rng() * 2.0 * Float.pi
        let z = rng() * 1.8 - 0.9
        let rho = sqrt(max(0.0, 1.0 - z * z))
        let rad: Float = i < 8 ? (0.14 + rng() * 0.14) : (0.045 + rng() * 0.085)
        craters.append(Crater(x: rho * cos(theta), y: rho * sin(theta), z: z, r: rad, depth: 0.10 + rng() * 0.12))
    }
    for py in 0..<H {
        let v = (Float(py) + 0.5) / Float(H)
        let lat = (v - 0.5) * Float.pi
        let cosLat = cos(lat), sinLat = sin(lat)
        for px in 0..<W {
            let u = (Float(px) + 0.5) / Float(W)
            let lon = u * 2.0 * Float.pi
            let sx = cosLat * cos(lon), sy = cosLat * sin(lon), sz = sinLat
            let regolith = fbm(sx * 3.6, sy * 3.6, sz * 3.6, 5, 307)
            let maria = fbm(sx * 1.7 + 2.1, sy * 1.7, sz * 1.7, 3, 359)
            var shade = lerp(0.42, 0.72, regolith)
            if maria < 0.46 {
                let mt = smooth(clamp01((0.46 - maria) / 0.16))
                shade = lerp(shade, 0.25 + regolith * 0.12, mt * 0.85)
            }
            for c in craters {
                let dot = max(-1.0, min(1.0, sx * c.x + sy * c.y + sz * c.z))
                let d = acos(dot)
                if d < c.r * 1.32 {
                    let q = d / c.r
                    if q < 0.82 {
                        let bowl = 1.0 - (q / 0.82) * (q / 0.82)
                        shade -= c.depth * bowl * 0.9
                    } else if q < 1.18 {
                        let rimT = sin((q - 0.82) / 0.36 * Float.pi)
                        shade += c.depth * rimT * 0.85
                    } else {
                        let ejecta = (1.32 - q) / 0.14
                        shade += c.depth * ejecta * 0.18
                    }
                }
            }
            let idx = (py * W + px) * 4
            moonPx[idx] = toByte(shade * 0.92)
            moonPx[idx + 1] = toByte(shade * 0.96)
            moonPx[idx + 2] = toByte(shade * 1.04)
            moonPx[idx + 3] = 255
        }
    }
    try saveRGBA(width: W, height: H, pixels: moonPx, url: outDir.appendingPathComponent("T_Moon_Color.png"))
}
"""


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".swift", delete=False, encoding="utf-8") as fh:
        fh.write(SWIFT_SOURCE)
        swift_path = Path(fh.name)
    try:
        subprocess.run(["swift", str(swift_path), str(OUT_DIR)], check=True)
    finally:
        swift_path.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
