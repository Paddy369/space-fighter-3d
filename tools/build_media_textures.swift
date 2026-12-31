import AppKit
import CoreGraphics
import Foundation

// Usage: sf_build_textures <downloadsDir> <outTexturesDir>
let dlDir = URL(fileURLWithPath: CommandLine.arguments[1])
let outDir = URL(fileURLWithPath: CommandLine.arguments[2])
let planetDir = dlDir.appendingPathComponent("planets")
let nebulaDir = dlDir.appendingPathComponent("nebulae")

struct ImgBuf {
    let w: Int
    let h: Int
    var px: [UInt8] // RGBA, 4 bytes per pixel
}

@inline(__always) func clamp01(_ v: Float) -> Float { return min(1.0, max(0.0, v)) }
@inline(__always) func toByte(_ v: Float) -> UInt8 { return UInt8(clamp01(v) * 255.0 + 0.5) }
@inline(__always) func lerp(_ a: Float, _ b: Float, _ t: Float) -> Float { return a + (b - a) * t }
@inline(__always) func smooth(_ t: Float) -> Float { let c = clamp01(t); return c * c * (3.0 - 2.0 * c) }

func loadImage(_ url: URL, targetW: Int, targetH: Int) -> ImgBuf {
    guard let img = NSImage(contentsOf: url),
          let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
        fatalError("Failed to load image: \(url.path)")
    }
    let w = targetW > 0 ? targetW : cg.width
    let h = targetH > 0 ? targetH : cg.height
    var px = [UInt8](repeating: 0, count: w * h * 4)
    let cs = CGColorSpaceCreateDeviceRGB()
    guard let ctx = CGContext(
        data: &px, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4,
        space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue
    ) else {
        fatalError("Failed to create CGContext for \(url.lastPathComponent)")
    }
    ctx.interpolationQuality = .high
    ctx.draw(cg, in: CGRect(x: 0, y: 0, width: w, height: h))
    return ImgBuf(w: w, h: h, px: px)
}

func loadOptionalImage(_ url: URL, targetW: Int, targetH: Int) -> ImgBuf? {
    guard FileManager.default.fileExists(atPath: url.path) else { return nil }
    guard let img = NSImage(contentsOf: url),
          img.cgImage(forProposedRect: nil, context: nil, hints: nil) != nil else { return nil }
    return loadImage(url, targetW: targetW, targetH: targetH)
}

func savePNG(_ buf: ImgBuf, name: String, keepAlpha: Bool = false) throws {
    let cs = CGColorSpaceCreateDeviceRGB()
    let data = Data(buf.px)
    let info: CGBitmapInfo = keepAlpha
        ? CGBitmapInfo(rawValue: CGImageAlphaInfo.last.rawValue)
        : CGBitmapInfo(rawValue: CGImageAlphaInfo.noneSkipLast.rawValue)
    guard let prov = CGDataProvider(data: data as CFData),
          let cg = CGImage(
              width: buf.w, height: buf.h, bitsPerComponent: 8, bitsPerPixel: 32,
              bytesPerRow: buf.w * 4, space: cs, bitmapInfo: info, provider: prov,
              decode: nil, shouldInterpolate: true, intent: .defaultIntent
          ) else {
        fatalError("Failed to create CGImage for \(name)")
    }
    let rep = NSBitmapImageRep(cgImage: cg)
    guard let png = rep.representation(using: .png, properties: [:]) else {
        fatalError("Failed to encode PNG for \(name)")
    }
    let out = outDir.appendingPathComponent(name)
    try png.write(to: out)
    print("Wrote \(name) (\(buf.w)x\(buf.h), \(png.count / 1024) KB)")
}

func sampleBilinear(_ buf: ImgBuf, u: Float, v: Float, wrapX: Bool = true) -> (Float, Float, Float) {
    let uu = wrapX ? (u - floor(u)) : clamp01(u)
    let vv = clamp01(v)
    let fx = uu * Float(buf.w - 1)
    let fy = vv * Float(buf.h - 1)
    let x0 = Int(fx)
    let y0 = Int(fy)
    let x1 = wrapX ? ((x0 + 1) % buf.w) : min(buf.w - 1, x0 + 1)
    let y1 = min(buf.h - 1, y0 + 1)
    let tx = fx - Float(x0)
    let ty = fy - Float(y0)
    let i00 = (y0 * buf.w + x0) * 4
    let i10 = (y0 * buf.w + x1) * 4
    let i01 = (y1 * buf.w + x0) * 4
    let i11 = (y1 * buf.w + x1) * 4
    func ch(_ o: Int) -> Float {
        let a = lerp(Float(buf.px[i00 + o]), Float(buf.px[i10 + o]), tx)
        let b = lerp(Float(buf.px[i01 + o]), Float(buf.px[i11 + o]), tx)
        return lerp(a, b, ty) / 255.0
    }
    return (ch(0), ch(1), ch(2))
}

func makeNormalFromLuma(_ src: ImgBuf, strength: Float) -> ImgBuf {
    let W = src.w, H = src.h
    var out = ImgBuf(w: W, h: H, px: [UInt8](repeating: 255, count: W * H * 4))
    func lum(_ x: Int, _ y: Int) -> Float {
        let xx = ((x % W) + W) % W
        let yy = max(0, min(H - 1, y))
        let i = (yy * W + xx) * 4
        return (0.299 * Float(src.px[i]) + 0.587 * Float(src.px[i + 1]) + 0.114 * Float(src.px[i + 2])) / 255.0
    }
    for y in 0..<H {
        for x in 0..<W {
            let l = lum(x - 1, y)
            let r = lum(x + 1, y)
            let u = lum(x, y - 1)
            let d = lum(x, y + 1)
            let dx = (l - r) * strength
            let dy = (u - d) * strength
            let dz: Float = 1.0
            let inv = 1.0 / sqrt(dx * dx + dy * dy + dz * dz)
            let i = (y * W + x) * 4
            out.px[i]     = toByte(dx * inv * 0.5 + 0.5)
            out.px[i + 1] = toByte(dy * inv * 0.5 + 0.5)
            out.px[i + 2] = toByte(dz * inv * 0.5 + 0.5)
            out.px[i + 3] = 255
        }
    }
    return out
}

// Tileable hash/FBM for procedural plasma noise
@inline(__always) func thash(_ x: Int, _ y: Int, _ period: Int, _ seed: Int) -> Float {
    let xx = ((x % period) + period) % period
    let yy = ((y % period) + period) % period
    var n = xx &* 374761393 &+ yy &* 668265263 &+ seed &* 1442695041
    n = (n ^ (n >> 13)) &* 1274126177
    n = n ^ (n >> 16)
    return Float(n & 0x7FFFFFFF) / Float(0x7FFFFFFF)
}

func tileNoise(_ u: Float, _ v: Float, _ period: Int, _ seed: Int) -> Float {
    let fx = u * Float(period)
    let fy = v * Float(period)
    let x0 = Int(floor(fx))
    let y0 = Int(floor(fy))
    let tx = smooth(fx - Float(x0))
    let ty = smooth(fy - Float(y0))
    let a = thash(x0, y0, period, seed)
    let b = thash(x0 + 1, y0, period, seed)
    let c = thash(x0, y0 + 1, period, seed)
    let d = thash(x0 + 1, y0 + 1, period, seed)
    return lerp(lerp(a, b, tx), lerp(c, d, tx), ty)
}

func tileFBM(_ u: Float, _ v: Float, basePeriod: Int, octaves: Int, seed: Int) -> Float {
    var sum: Float = 0, amp: Float = 0.5, norm: Float = 0
    var p = basePeriod
    for i in 0..<octaves {
        sum += amp * tileNoise(u, v, p, seed + i * 37)
        norm += amp
        p *= 2
        amp *= 0.5
    }
    return sum / norm
}

func tileRidged(_ u: Float, _ v: Float, basePeriod: Int, octaves: Int, seed: Int) -> Float {
    var sum: Float = 0, amp: Float = 0.5, norm: Float = 0
    var p = basePeriod
    for i in 0..<octaves {
        let n = 1.0 - abs(tileNoise(u, v, p, seed + i * 53) * 2.0 - 1.0)
        sum += amp * (n * n)
        norm += amp
        p *= 2
        amp *= 0.5
    }
    return sum / norm
}

func gradeChannel(_ v: Float, lift: Float, gain: Float, gamma: Float) -> Float {
    return clamp01(pow(max(0.0, v * gain + lift), gamma))
}

func blendNebulaPatch(
    into sky: inout ImgBuf,
    nebula: ImgBuf,
    centerU: Float,
    centerV: Float,
    spanU: Float,
    spanV: Float,
    tint: (Float, Float, Float),
    strength: Float,
    rotRad: Float = 0.0
) {
    let W = sky.w, H = sky.h
    let cosR = cos(rotRad), sinR = sin(rotRad)
    for y in 0..<H {
        let v = (Float(y) + 0.5) / Float(H)
        let latFade = 0.45 + 0.55 * pow(max(0.0, sin(v * Float.pi)), 0.75)
        let dv = (v - centerV) / spanV
        if abs(dv) > 1.05 { continue }
        for x in 0..<W {
            let u = (Float(x) + 0.5) / Float(W)
            var du = u - centerU
            if du > 0.5 { du -= 1.0 }
            if du < -0.5 { du += 1.0 }
            du /= spanU
            if abs(du) > 1.05 { continue }
            let r2 = du * du + dv * dv
            if r2 >= 1.0 { continue }
            let mask = pow(max(0.0, cos(sqrt(r2) * Float.pi * 0.5)), 1.8) * latFade
            if mask < 0.004 { continue }
            let su = 0.5 + (du * cosR - dv * sinR) * 0.48
            let sv = 0.5 + (du * sinR + dv * cosR) * 0.48
            let (nr, ng, nb) = sampleBilinear(nebula, u: su, v: sv, wrapX: false)
            // Emphasize bright nebula filaments over black photo background
            let lum = 0.299 * nr + 0.587 * ng + 0.114 * nb
            let boost = smooth(clamp01((lum - 0.06) / 0.65))
            let amt = mask * strength * (0.35 + 0.85 * boost)
            // Mix original nebula color with sector tint so Hubble/JWST detail shines through
            let ar = lerp(nr, lum * tint.0 * 1.45, 0.58) * amt
            let ag = lerp(ng, lum * tint.1 * 1.45, 0.58) * amt
            let ab = lerp(nb, lum * tint.2 * 1.45, 0.58) * amt
            let idx = (y * W + x) * 4
            let br = Float(sky.px[idx]) / 255.0
            let bg = Float(sky.px[idx + 1]) / 255.0
            let bb = Float(sky.px[idx + 2]) / 255.0
            // Screen blend keeps stars visible without clipping
            sky.px[idx]     = toByte(1.0 - (1.0 - br) * (1.0 - clamp01(ar)))
            sky.px[idx + 1] = toByte(1.0 - (1.0 - bg) * (1.0 - clamp01(ag)))
            sky.px[idx + 2] = toByte(1.0 - (1.0 - bb) * (1.0 - clamp01(ab)))
        }
    }
}

try FileManager.default.createDirectory(at: outDir, withIntermediateDirectories: true)

// --- 1. PLANETARY TEXTURES (Solar System Scope CC BY 4.0) ---
print("Building photographic planet textures...")
let earth4k = loadImage(planetDir.appendingPathComponent("earth_daymap.jpg"), targetW: 4096, targetH: 2048)
let earth2k = loadImage(planetDir.appendingPathComponent("earth_daymap.jpg"), targetW: 2048, targetH: 1024)
let clouds2k = loadImage(planetDir.appendingPathComponent("earth_clouds.jpg"), targetW: 2048, targetH: 1024)
let night2k = loadImage(planetDir.appendingPathComponent("earth_nightmap.jpg"), targetW: 2048, targetH: 1024)
let mars4k = loadImage(planetDir.appendingPathComponent("mars.jpg"), targetW: 4096, targetH: 2048)
let saturn4k = loadImage(planetDir.appendingPathComponent("saturn.jpg"), targetW: 4096, targetH: 2048)
let moon2k = loadImage(planetDir.appendingPathComponent("moon.jpg"), targetW: 2048, targetH: 1024)
let jupiter4k = loadImage(planetDir.appendingPathComponent("jupiter.jpg"), targetW: 4096, targetH: 2048)
let venus2k = loadImage(planetDir.appendingPathComponent("venus_atmosphere.jpg"), targetW: 2048, targetH: 1024)

// Earth (Mission 10) — slightly richer royal-blue oceans & vivid green/desert contrast
var earthOut = earth4k
for i in stride(from: 0, to: earthOut.px.count, by: 4) {
    let r = Float(earthOut.px[i]) / 255.0
    let g = Float(earthOut.px[i + 1]) / 255.0
    let b = Float(earthOut.px[i + 2]) / 255.0
    earthOut.px[i]     = toByte(gradeChannel(r * 1.06, lift: 0.0, gain: 1.04, gamma: 0.94))
    earthOut.px[i + 1] = toByte(gradeChannel(g * 1.08, lift: 0.0, gain: 1.05, gamma: 0.92))
    earthOut.px[i + 2] = toByte(gradeChannel(b * 1.15, lift: 0.0, gain: 1.08, gamma: 0.90))
}
try savePNG(earthOut, name: "T_Earth_Color.png")

// Earth Clouds (2048x1024)
var cloudsOut = ImgBuf(w: 2048, h: 1024, px: [UInt8](repeating: 255, count: 2048 * 1024 * 4))
for i in stride(from: 0, to: cloudsOut.px.count, by: 4) {
    let c = Float(clouds2k.px[i]) / 255.0
    let boosted = toByte(smooth(clamp01((c - 0.10) / 0.80)))
    cloudsOut.px[i] = boosted; cloudsOut.px[i + 1] = boosted; cloudsOut.px[i + 2] = boosted; cloudsOut.px[i + 3] = 255
}
try savePNG(cloudsOut, name: "T_Earth_Clouds.png")

// Earth Night City Lights (2048x1024)
var nightOut = ImgBuf(w: 2048, h: 1024, px: [UInt8](repeating: 255, count: 2048 * 1024 * 4))
for i in stride(from: 0, to: nightOut.px.count, by: 4) {
    let r = Float(night2k.px[i]) / 255.0
    let g = Float(night2k.px[i + 1]) / 255.0
    let b = Float(night2k.px[i + 2]) / 255.0
    let city = smooth(clamp01((r * 0.6 + g * 0.35 + b * 0.05 - 0.16) / 0.55))
    nightOut.px[i]     = toByte(city * 1.0)
    nightOut.px[i + 1] = toByte(city * 0.78)
    nightOut.px[i + 2] = toByte(city * 0.38)
    nightOut.px[i + 3] = 255
}
try savePNG(nightOut, name: "T_Earth_Night.png")

// Mars (Missions 4, 5, 9) — crisp iron-oxide contrast
var marsOut = mars4k
for i in stride(from: 0, to: marsOut.px.count, by: 4) {
    let r = Float(marsOut.px[i]) / 255.0
    let g = Float(marsOut.px[i + 1]) / 255.0
    let b = Float(marsOut.px[i + 2]) / 255.0
    marsOut.px[i]     = toByte(gradeChannel(r, lift: 0.0, gain: 1.12, gamma: 0.96))
    marsOut.px[i + 1] = toByte(gradeChannel(g, lift: 0.0, gain: 1.04, gamma: 1.02))
    marsOut.px[i + 2] = toByte(gradeChannel(b, lift: 0.0, gain: 0.98, gamma: 1.06))
}
try savePNG(marsOut, name: "T_Mars_Color.png")

// Saturn (Mission 8) — lush creamy gold
var saturnOut = saturn4k
for i in stride(from: 0, to: saturnOut.px.count, by: 4) {
    let r = Float(saturnOut.px[i]) / 255.0
    let g = Float(saturnOut.px[i + 1]) / 255.0
    let b = Float(saturnOut.px[i + 2]) / 255.0
    saturnOut.px[i]     = toByte(gradeChannel(r, lift: 0.0, gain: 1.08, gamma: 0.95))
    saturnOut.px[i + 1] = toByte(gradeChannel(g, lift: 0.0, gain: 1.05, gamma: 0.96))
    saturnOut.px[i + 2] = toByte(gradeChannel(b, lift: 0.0, gain: 0.96, gamma: 1.0))
}
try savePNG(saturnOut, name: "T_Saturn_Color.png")

// Saturn Rings (real Cassini radial strip 2048x128 RGBA)
let rawRing = loadImage(planetDir.appendingPathComponent("saturn_ring_alpha.png"), targetW: 2048, targetH: 128)
try savePNG(rawRing, name: "T_Saturn_Rings.png", keepAlpha: true)

// Moon (real LRO)
var moonOut = moon2k
for i in stride(from: 0, to: moonOut.px.count, by: 4) {
    let l = Float(moonOut.px[i]) / 255.0
    let c = gradeChannel(l, lift: 0.0, gain: 1.12, gamma: 1.04)
    moonOut.px[i]     = toByte(c * 0.97)
    moonOut.px[i + 1] = toByte(c * 0.98)
    moonOut.px[i + 2] = toByte(c * 1.02)
}
try savePNG(moonOut, name: "T_Moon_Color.png")

// Sirius Prime (M1–M3): photorealistic alien crimson-terracotta continents blended with real Mars terrain + sapphire seas!
var siriusOut = ImgBuf(w: 4096, h: 2048, px: [UInt8](repeating: 255, count: 4096 * 2048 * 4))
for y in 0..<2048 {
    let lat = abs((Float(y) + 0.5) / 2048.0 - 0.5) * 2.0
    for x in 0..<4096 {
        let sx = (x + 1433) % 4096
        let sy = 2047 - y
        let si = (sy * 4096 + sx) * 4
        let mIdx = (y * 4096 + ((x + 900) % 4096)) * 4
        let mLum = Float(mars4k.px[mIdx]) / 255.0
        let r = Float(earth4k.px[si]) / 255.0
        let g = Float(earth4k.px[si + 1]) / 255.0
        let b = Float(earth4k.px[si + 2]) / 255.0
        // Perturb coastlines with real Mars elevation texture so Sirius Prime reads as its own alien world
        let rawOcean = ((b - max(r, g * 0.90)) * 5.0 + 0.25) + (mLum - 0.52) * 1.15
        let isOcean = smooth(clamp01(rawOcean + 0.3))
        let landLum = clamp01(0.55 * mLum + 0.25 * r + 0.20 * g)
        let oceanLum = clamp01(0.3 * g + 0.5 * b + 0.2 * mLum)
        // Rich sapphire-cyan alien seas
        let oR = lerp(0.012, 0.055, oceanLum)
        let oG = lerp(0.11, 0.44, oceanLum)
        let oB = lerp(0.24, 0.72, oceanLum)
        // Dramatic crimson-terracotta, canyon-ochre & warm amber alien highlands
        let lR = lerp(0.34, 0.94, pow(landLum, 0.78))
        let lG = lerp(0.10, 0.44, pow(landLum, 1.05))
        let lB = lerp(0.07, 0.20, pow(landLum, 1.30))
        var oRed = lerp(lR, oR, isOcean)
        var oGrn = lerp(lG, oG, isOcean)
        var oBlu = lerp(lB, oB, isOcean)
        if lat > 0.79 {
            let ice = smooth((lat - 0.79) / 0.14)
            oRed = lerp(oRed, 0.68, ice)
            oGrn = lerp(oGrn, 0.92, ice)
            oBlu = lerp(oBlu, 0.99, ice)
        }
        let oi = (y * 4096 + x) * 4
        siriusOut.px[oi]     = toByte(oRed)
        siriusOut.px[oi + 1] = toByte(oGrn)
        siriusOut.px[oi + 2] = toByte(oBlu)
    }
}
try savePNG(siriusOut, name: "T_SiriusPrime_Color.png")

// Sirius Prime Clouds (shifted + flipped real clouds so it reads as a unique world)
var siriusClouds = ImgBuf(w: 2048, h: 1024, px: [UInt8](repeating: 255, count: 2048 * 1024 * 4))
for y in 0..<1024 {
    for x in 0..<2048 {
        let sx = (x + 860) % 2048
        let sy = 1023 - y
        let c = Float(clouds2k.px[(sy * 2048 + sx) * 4]) / 255.0
        let v = toByte(smooth(clamp01((c - 0.14) / 0.78)))
        let oi = (y * 2048 + x) * 4
        siriusClouds.px[oi] = v; siriusClouds.px[oi + 1] = v; siriusClouds.px[oi + 2] = v
    }
}
try savePNG(siriusClouds, name: "T_SiriusPrime_Clouds.png")

// Tarymar (Mission 6): emerald-jade oceans & violet-amber continents blended with Venus swirls
var tarymarOut = ImgBuf(w: 4096, h: 2048, px: [UInt8](repeating: 255, count: 4096 * 2048 * 4))
for y in 0..<2048 {
    let lat = abs((Float(y) + 0.5) / 2048.0 - 0.5) * 2.0
    for x in 0..<4096 {
        let sx = (x + 2600) % 4096
        let si = (y * 4096 + sx) * 4
        let r = Float(earth4k.px[si]) / 255.0
        let g = Float(earth4k.px[si + 1]) / 255.0
        let b = Float(earth4k.px[si + 2]) / 255.0
        let isOcean = clamp01(((b - max(r, g * 0.90)) * 5.0 + 0.30))
        let landLum = clamp01(0.45 * r + 0.45 * g + 0.10 * b)
        let (vr, vg, _) = sampleBilinear(venus2k, u: Float(x) / 4096.0, v: Float(y) / 2048.0)
        let swirl = (vr + vg) * 0.5
        let oR = lerp(0.015, 0.08, swirl)
        let oG = lerp(0.18, 0.54, b * 0.65 + swirl * 0.35)
        let oB = lerp(0.14, 0.42, b * 0.60 + swirl * 0.40)
        let lR = lerp(0.32, 0.88, pow(landLum, 0.85))
        let lG = lerp(0.16, 0.64, landLum * 0.8 + swirl * 0.2)
        let lB = lerp(0.28, 0.24, landLum)
        var oRed = lerp(lR, oR, isOcean)
        var oGrn = lerp(lG, oG, isOcean)
        var oBlu = lerp(lB, oB, isOcean)
        if lat > 0.80 {
            let ice = smooth((lat - 0.80) / 0.14)
            oRed = lerp(oRed, 0.68, ice); oGrn = lerp(oGrn, 0.96, ice); oBlu = lerp(oBlu, 0.94, ice)
        }
        let oi = (y * 4096 + x) * 4
        tarymarOut.px[oi] = toByte(oRed); tarymarOut.px[oi + 1] = toByte(oGrn); tarymarOut.px[oi + 2] = toByte(oBlu)
    }
}
try savePNG(tarymarOut, name: "T_Tarymar_Color.png")

// Centauri (Mission 7): real Jupiter storm bands color-graded into luminous turquoise-cobalt & golden-amber!
var centauriOut = ImgBuf(w: 4096, h: 2048, px: [UInt8](repeating: 255, count: 4096 * 2048 * 4))
for i in stride(from: 0, to: centauriOut.px.count, by: 4) {
    let r = Float(jupiter4k.px[i]) / 255.0
    let g = Float(jupiter4k.px[i + 1]) / 255.0
    let b = Float(jupiter4k.px[i + 2]) / 255.0
    let warmth = clamp01((r - b) * 1.9)
    let lum = 0.35 * r + 0.45 * g + 0.20 * b
    let cR = lerp(lerp(0.02, 0.14, lum), 0.96, warmth * 0.85)
    let cG = lerp(lerp(0.14, 0.56, lum), 0.72, warmth * 0.78)
    let cB = lerp(lerp(0.32, 0.86, lum), 0.24, warmth * 0.78)
    centauriOut.px[i] = toByte(cR); centauriOut.px[i + 1] = toByte(cG); centauriOut.px[i + 2] = toByte(cB)
}
try savePNG(centauriOut, name: "T_Centauri_Color.png")

// Normal maps (crisp relief on Earth/planets and Moon craters)
try savePNG(makeNormalFromLuma(earth2k, strength: 3.2), name: "T_Planet_Normal.png")
try savePNG(makeNormalFromLuma(moon2k, strength: 4.5), name: "T_Moon_Normal.png")

// --- 2. 5 SEAMLESS 4K DEEP-SPACE NEBULA SKYBOXES (Milky Way + NASA JWST/Hubble) ---
print("Building 5 seamless 4K deep-space nebula skyboxes...")
let mwBase = loadImage(planetDir.appendingPathComponent("stars_milky_way.jpg"), targetW: 4096, targetH: 2048)

let carina = loadOptionalImage(nebulaDir.appendingPathComponent("carina_webb.jpg"), targetW: 1536, targetH: 1024)
let mystic = loadOptionalImage(nebulaDir.appendingPathComponent("mystic_mountain_hubble.jpg"), targetW: 1280, targetH: 1024)
let rosette = loadOptionalImage(nebulaDir.appendingPathComponent("rosette_nebula.jpg"), targetW: 1280, targetH: 1024)
let eagle = loadOptionalImage(nebulaDir.appendingPathComponent("eagle_wise.jpg"), targetW: 1280, targetH: 1024)
let orion = loadOptionalImage(nebulaDir.appendingPathComponent("orion_nebula.jpg"), targetW: 1024, targetH: 1024)
let helix = loadOptionalImage(nebulaDir.appendingPathComponent("helix_nebula.jpg"), targetW: 1280, targetH: 1024)
let lagoon = loadOptionalImage(nebulaDir.appendingPathComponent("lagoon_nebula.jpg"), targetW: 1280, targetH: 1024)

func makeSkyBase(gain: Float, gamma: Float, tint: (Float, Float, Float)) -> ImgBuf {
    var sky = ImgBuf(w: mwBase.w, h: mwBase.h, px: [UInt8](repeating: 255, count: mwBase.px.count))
    for i in stride(from: 0, to: mwBase.px.count, by: 4) {
        let r = Float(mwBase.px[i]) / 255.0
        let g = Float(mwBase.px[i + 1]) / 255.0
        let b = Float(mwBase.px[i + 2]) / 255.0
        let lum = 0.299 * r + 0.587 * g + 0.114 * b
        // Keep stars ultra-crisp while giving velvet deep-space midtones
        let sr = pow(max(0.0, r * gain), gamma) * tint.0
        let sg = pow(max(0.0, g * gain), gamma) * tint.1
        let sb = pow(max(0.0, b * gain), gamma) * tint.2
        let starBoost = smooth(clamp01((lum - 0.34) / 0.38)) * 0.65
        sky.px[i]     = toByte(sr + starBoost * r)
        sky.px[i + 1] = toByte(sg + starBoost * g)
        sky.px[i + 2] = toByte(sb + starBoost * b)
    }
    return sky
}

// 1) Sirius Nebula (M1-M3): Electric sapphire, deep cyan & royal violet JWST Cosmic Cliffs
var skySirius = makeSkyBase(gain: 1.42, gamma: 0.95, tint: (0.82, 0.94, 1.30))
if let n = carina {
    blendNebulaPatch(into: &skySirius, nebula: n, centerU: 0.26, centerV: 0.48, spanU: 0.36, spanV: 0.42, tint: (0.14, 0.62, 1.0), strength: 0.68, rotRad: 0.18)
    blendNebulaPatch(into: &skySirius, nebula: n, centerU: 0.72, centerV: 0.54, spanU: 0.34, spanV: 0.40, tint: (0.48, 0.20, 0.96), strength: 0.58, rotRad: -0.32)
}
if let n = helix {
    blendNebulaPatch(into: &skySirius, nebula: n, centerU: 0.50, centerV: 0.40, spanU: 0.30, spanV: 0.36, tint: (0.08, 0.85, 0.95), strength: 0.52, rotRad: 0.45)
}
if let n = mystic {
    blendNebulaPatch(into: &skySirius, nebula: n, centerU: 0.04, centerV: 0.46, spanU: 0.28, spanV: 0.34, tint: (0.28, 0.50, 0.98), strength: 0.48, rotRad: -0.15)
}
// South-polar nebula clouds visible from the top-down Tactical 2.5D camera!
if let n = carina {
    blendNebulaPatch(into: &skySirius, nebula: n, centerU: 0.25, centerV: 0.86, spanU: 0.55, spanV: 0.28, tint: (0.14, 0.62, 1.0), strength: 0.68, rotRad: 0.25)
    blendNebulaPatch(into: &skySirius, nebula: n, centerU: 0.75, centerV: 0.88, spanU: 0.55, spanV: 0.28, tint: (0.56, 0.22, 0.98), strength: 0.62, rotRad: -0.22)
}
try savePNG(skySirius, name: "T_Sky_SiriusNebula.png")

// 2) Crimson Rift (M4-M5): Fiery crimson, burnt amber & magenta warzone rift
var skyCrimson = makeSkyBase(gain: 1.38, gamma: 0.96, tint: (1.22, 0.82, 0.92))
if let n = rosette {
    blendNebulaPatch(into: &skyCrimson, nebula: n, centerU: 0.30, centerV: 0.48, spanU: 0.38, spanV: 0.44, tint: (1.0, 0.22, 0.14), strength: 0.74, rotRad: 0.22)
}
if let n = carina {
    blendNebulaPatch(into: &skyCrimson, nebula: n, centerU: 0.70, centerV: 0.52, spanU: 0.38, spanV: 0.42, tint: (0.98, 0.44, 0.14), strength: 0.66, rotRad: -0.25)
}
if let n = lagoon {
    blendNebulaPatch(into: &skyCrimson, nebula: n, centerU: 0.96, centerV: 0.45, spanU: 0.30, spanV: 0.36, tint: (0.85, 0.14, 0.52), strength: 0.56, rotRad: 0.12)
}
if let n = carina {
    blendNebulaPatch(into: &skyCrimson, nebula: n, centerU: 0.22, centerV: 0.86, spanU: 0.58, spanV: 0.28, tint: (1.0, 0.24, 0.14), strength: 0.72, rotRad: 0.18)
    blendNebulaPatch(into: &skyCrimson, nebula: n, centerU: 0.76, centerV: 0.88, spanU: 0.55, spanV: 0.28, tint: (0.88, 0.18, 0.56), strength: 0.64, rotRad: -0.20)
}
try savePNG(skyCrimson, name: "T_Sky_CrimsonRift.png")

// 3) Emerald Veil (M6-M7): Luminous emerald-teal, turquoise & warm gold nebula
var skyEmerald = makeSkyBase(gain: 1.40, gamma: 0.94, tint: (0.78, 1.18, 1.08))
if let n = eagle {
    blendNebulaPatch(into: &skyEmerald, nebula: n, centerU: 0.28, centerV: 0.50, spanU: 0.36, spanV: 0.42, tint: (0.12, 0.92, 0.68), strength: 0.68, rotRad: -0.20)
}
if let n = helix {
    blendNebulaPatch(into: &skyEmerald, nebula: n, centerU: 0.72, centerV: 0.46, spanU: 0.34, spanV: 0.40, tint: (0.14, 0.74, 0.98), strength: 0.62, rotRad: 0.30)
}
if let n = carina {
    blendNebulaPatch(into: &skyEmerald, nebula: n, centerU: 0.50, centerV: 0.58, spanU: 0.30, spanV: 0.36, tint: (0.94, 0.74, 0.24), strength: 0.48, rotRad: 0.08)
    blendNebulaPatch(into: &skyEmerald, nebula: n, centerU: 0.28, centerV: 0.86, spanU: 0.58, spanV: 0.28, tint: (0.10, 0.92, 0.66), strength: 0.72, rotRad: -0.18)
    blendNebulaPatch(into: &skyEmerald, nebula: n, centerU: 0.78, centerV: 0.88, spanU: 0.55, spanV: 0.28, tint: (0.16, 0.72, 1.0), strength: 0.62, rotRad: 0.22)
}
try savePNG(skyEmerald, name: "T_Sky_EmeraldVeil.png")

// 4) Saturn Gold (M8-M9): Warm golden Milky Way core, deep indigo dust & amber nebula clouds
var skySaturn = makeSkyBase(gain: 1.45, gamma: 0.92, tint: (1.26, 1.08, 0.84))
if let n = carina {
    blendNebulaPatch(into: &skySaturn, nebula: n, centerU: 0.32, centerV: 0.48, spanU: 0.40, spanV: 0.44, tint: (1.0, 0.70, 0.24), strength: 0.72, rotRad: 0.14)
}
if let n = lagoon {
    blendNebulaPatch(into: &skySaturn, nebula: n, centerU: 0.74, centerV: 0.50, spanU: 0.34, spanV: 0.38, tint: (0.86, 0.38, 0.18), strength: 0.56, rotRad: -0.28)
}
if let n = mystic {
    blendNebulaPatch(into: &skySaturn, nebula: n, centerU: 0.52, centerV: 0.38, spanU: 0.28, spanV: 0.34, tint: (0.36, 0.46, 0.88), strength: 0.42, rotRad: 0.40)
}
if let n = carina {
    blendNebulaPatch(into: &skySaturn, nebula: n, centerU: 0.28, centerV: 0.86, spanU: 0.58, spanV: 0.28, tint: (1.0, 0.68, 0.22), strength: 0.70, rotRad: 0.14)
    blendNebulaPatch(into: &skySaturn, nebula: n, centerU: 0.76, centerV: 0.88, spanU: 0.55, spanV: 0.28, tint: (0.38, 0.44, 0.94), strength: 0.60, rotRad: -0.24)
}
try savePNG(skySaturn, name: "T_Sky_SaturnGold.png")

// 5) Sol Deep (M10): Rich deep cosmic indigo Milky Way with vivid Orion/blue accents
var skySol = makeSkyBase(gain: 1.48, gamma: 0.92, tint: (0.88, 1.00, 1.28))
if let n = orion {
    blendNebulaPatch(into: &skySol, nebula: n, centerU: 0.24, centerV: 0.48, spanU: 0.30, spanV: 0.36, tint: (0.28, 0.62, 1.0), strength: 0.58, rotRad: 0.25)
}
if let n = carina {
    blendNebulaPatch(into: &skySol, nebula: n, centerU: 0.68, centerV: 0.52, spanU: 0.36, spanV: 0.40, tint: (0.42, 0.26, 0.92), strength: 0.54, rotRad: -0.18)
}
if let n = eagle {
    blendNebulaPatch(into: &skySol, nebula: n, centerU: 0.95, centerV: 0.48, spanU: 0.28, spanV: 0.34, tint: (0.92, 0.48, 0.26), strength: 0.46, rotRad: 0.10)
}
if let n = carina {
    blendNebulaPatch(into: &skySol, nebula: n, centerU: 0.24, centerV: 0.86, spanU: 0.56, spanV: 0.28, tint: (0.24, 0.62, 1.0), strength: 0.68, rotRad: 0.20)
    blendNebulaPatch(into: &skySol, nebula: n, centerU: 0.74, centerV: 0.88, spanU: 0.56, spanV: 0.28, tint: (0.50, 0.24, 0.96), strength: 0.62, rotRad: -0.18)
}
try savePNG(skySol, name: "T_Sky_SolDeep.png")

// --- 3. VFX UTILITY TEXTURES ---
print("Building VFX utility textures (T_NebulaWisp, T_HexShield, T_PlasmaNoise)...")

// T_NebulaWisp (1024x1024) — soft radial-masked cloud wisp from JWST Carina
var wisp = ImgBuf(w: 1024, h: 1024, px: [UInt8](repeating: 0, count: 1024 * 1024 * 4))
for y in 0..<1024 {
    let v = (Float(y) + 0.5) / 1024.0
    let dy = (v - 0.5) * 2.0
    for x in 0..<1024 {
        let u = (Float(x) + 0.5) / 1024.0
        let dx = (u - 0.5) * 2.0
        let r = sqrt(dx * dx + dy * dy)
        if r >= 1.0 { continue }
        let edge = pow(max(0.0, cos(r * Float.pi * 0.5)), 2.2)
        let n1 = tileFBM(u, v, basePeriod: 4, octaves: 5, seed: 701)
        let n2 = tileRidged(u + n1 * 0.15, v - n1 * 0.12, basePeriod: 6, octaves: 4, seed: 809)
        var cr = n1 * 0.8 + n2 * 0.5
        var cg = n1 * 0.7 + n2 * 0.6
        var cb = n1 * 0.9 + n2 * 0.7
        if let n = carina {
            let (nr, ng, nb) = sampleBilinear(n, u: u, v: v, wrapX: false)
            cr = lerp(cr, nr, 0.55)
            cg = lerp(cg, ng, 0.55)
            cb = lerp(cb, nb, 0.55)
        }
        let fade = edge * smooth(clamp01((n1 - 0.20) / 0.65))
        let i = (y * 1024 + x) * 4
        wisp.px[i]     = toByte(cr * fade)
        wisp.px[i + 1] = toByte(cg * fade)
        wisp.px[i + 2] = toByte(cb * fade)
        wisp.px[i + 3] = 255
    }
}
try savePNG(wisp, name: "T_NebulaWisp.png")

// T_HexShield (1024x1024) — exact seamless Voronoi honeycomb hex energy grid (zero gaps/triangles)
var hex = ImgBuf(w: 1024, h: 1024, px: [UInt8](repeating: 255, count: 1024 * 1024 * 4))
let cols = 12
let rows = 14
// Place staggered hex cell centers in periodic [0,1)x[0,1) wrapped space
var hexCenters: [(Float, Float)] = []
for r in 0..<rows {
    for c in 0..<cols {
        let off: Float = (r & 1) == 1 ? 0.5 : 0.0
        hexCenters.append(((Float(c) + off) / Float(cols), (Float(r) + 0.5) / Float(rows)))
    }
}
for y in 0..<1024 {
    let v = (Float(y) + 0.5) / 1024.0
    for x in 0..<1024 {
        let u = (Float(x) + 0.5) / 1024.0
        var d1: Float = 1e9
        var d2: Float = 1e9
        for (cx, cy) in hexCenters {
            var dx = abs(u - cx)
            if dx > 0.5 { dx = 1.0 - dx }
            var dy = abs(v - cy)
            if dy > 0.5 { dy = 1.0 - dy }
            let d = sqrt(dx * dx + dy * dy)
            if d < d1 {
                d2 = d1; d1 = d
            } else if d < d2 {
                d2 = d
            }
        }
        let edgeDist = (d2 - d1) * Float(cols)
        let crisp = smooth(1.0 - clamp01(edgeDist / 0.075))
        let glow  = pow(1.0 - clamp01(edgeDist / 0.28), 2.5)
        let cellFill = 0.06 + 0.14 * tileNoise(u, v, 8, 911)
        let i = (y * 1024 + x) * 4
        hex.px[i]     = toByte(crisp)
        hex.px[i + 1] = toByte(glow)
        hex.px[i + 2] = toByte(cellFill)
        hex.px[i + 3] = 255
    }
}
try savePNG(hex, name: "T_HexShield.png")

// T_PlasmaNoise (1024x1024) — seamless tileable RGB turbulent energy noise
// R: smooth multi-octave FBM, G: ridged plasma arcs, B: crisp spark/ember cells
var pnoise = ImgBuf(w: 1024, h: 1024, px: [UInt8](repeating: 255, count: 1024 * 1024 * 4))
for y in 0..<1024 {
    let v = Float(y) / 1024.0
    for x in 0..<1024 {
        let u = Float(x) / 1024.0
        let r = tileFBM(u, v, basePeriod: 4, octaves: 5, seed: 101)
        let g = tileRidged(u + r * 0.08, v - r * 0.08, basePeriod: 6, octaves: 4, seed: 223)
        let b = pow(tileRidged(u, v, basePeriod: 12, octaves: 3, seed: 409), 2.2)
        let i = (y * 1024 + x) * 4
        pnoise.px[i]     = toByte(r)
        pnoise.px[i + 1] = toByte(g)
        pnoise.px[i + 2] = toByte(b)
        pnoise.px[i + 3] = 255
    }
}
try savePNG(pnoise, name: "T_PlasmaNoise.png")
print("All visual textures built cleanly!")
