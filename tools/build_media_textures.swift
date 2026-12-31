import AppKit
import CoreGraphics
import Foundation

// Usage: sf_build_textures <downloadsDir> <outTexturesDir> [sky] [worlds] [effects]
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

// Gradients use the original 16-bit altimeter readings. The Moon's unsigned
// heights have a constant bias, which cancels out in the finite differences.
func altimeter(file: String, moon: Bool) throws -> [Int16] {
    let source = planetDir.appendingPathComponent(file)
    let w = 5760, h = 2880
    var buffer = [Int16](repeating: 0, count: w * h)
    if moon {
        let task = Process(), pipe = Pipe()
        task.executableURL = URL(fileURLWithPath: "/usr/bin/env")
        task.arguments = ["ffmpeg", "-v", "error", "-i", source.path, "-pix_fmt", "gray16le", "-f", "rawvideo", "-"]
        task.standardOutput = pipe
        try task.run()
        let raw = pipe.fileHandleForReading.readDataToEndOfFile()
        task.waitUntilExit()
        precondition(task.terminationStatus == 0 && raw.count == 2 * buffer.count)
        raw.withUnsafeBytes { bytes in
            let values = bytes.bindMemory(to: UInt16.self)
            for i in buffer.indices {
                buffer[i] = Int16(clamping: Int(UInt16(littleEndian: values[i])) - 20000)
            }
        }
    } else {
        let raw = try Data(contentsOf: source)
        precondition(raw.count == 2 * buffer.count)
        // MOLA MEG016 starts at Greenwich. The albedo starts at 180° W.
        raw.withUnsafeBytes { bytes in
            let values = bytes.bindMemory(to: Int16.self)
            for i in buffer.indices {
                let j = i + (i % w < w/2 ? w/2 : -w/2)
                buffer[i] = Int16(bigEndian: values[j])
            }
        }
    }
    return buffer
}

func relief(_ data: [Int16], metersPerUnit: Float, radius: Float, exaggeration: Float) -> ImgBuf {
    let w = 4096, h = 2048, srcW = 5760, srcH = 2880
    let scale = metersPerUnit * exaggeration / (2 * .pi * radius / Float(srcH))
    var result = ImgBuf(w: w, h: h, px: [UInt8](repeating: 255, count: w*h*4))
    for y in 0..<h {
        let v = (Float(y) + 0.5) / Float(h)
        let y0 = min(srcH-2, max(1, Int(v * Float(srcH))))
        let cosLatitude = max(0.25, sin(v * .pi))
        for x in 0..<w {
            let x0 = (2*x+1)*srcW/(2*w)
            let i = y0 * srcW + x0
            let west = y0*srcW + (x0 + srcW - 1) % srcW
            let east = y0*srcW + (x0 + 1) % srcW
            let dx = (Float(data[west]) - Float(data[east])) * scale / cosLatitude
            let dy = (Float(data[i-srcW]) - Float(data[i+srcW])) * scale
            let z = 0.5 / sqrt(1 + dx*dx + dy*dy)
            let dst = (y*w+x)*4
            result.px[dst] = toByte(dx*z+0.5)
            result.px[dst+1] = toByte(dy*z+0.5)
            result.px[dst+2] = toByte(z+0.5)
        }
    }
    return result
}

func buildPlanets() throws {
    let moon = try altimeter(file: "ldem_16_uint.tif", moon: true)
    let mars = try altimeter(file: "megt90n000eb.img", moon: false)
    try savePNG(relief(moon, metersPerUnit: 0.5, radius: 1737400, exaggeration: 2.8), name: "T_Moon_Normal.png")
    try savePNG(relief(mars, metersPerUnit: 1, radius: 3390000, exaggeration: 4.2), name: "T_Mars_Normal.png")
    func world(_ name: String) -> ImgBuf {
        loadImage(planetDir.appendingPathComponent(name), targetW: 4096, targetH: 2048)
    }
    let elevation = world("gebco_08_rev_elev_5400x2700.tif")
    try savePNG(makeNormalFromLuma(elevation, strength: 1.8), name: "T_Planet_Normal.png")
    try savePNG(world("lroc_color_16bit_srgb_4k.tif"), name: "T_Moon_Color.png")
    try savePNG(world("earth_daymap.jpg"), name: "T_Earth_Color.png")
    try savePNG(world("saturn.jpg"), name: "T_Saturn_Color.png")
    let mars4k = world("mars.jpg")
    try savePNG(mars4k, name: "T_Mars_Color.png")
    var cities = world("BlackMarble_2016_3km_gray.jpg")
    var clouds = world("earth_clouds.jpg")
    for i in stride(from: 0, to: cities.px.count, by: 4) {
        let lights = toByte(pow(max(0, (Float(cities.px[i])-4)/251), 0.72))
        let opacity = toByte(pow(Float(clouds.px[i])/255, 1.28))
        for j in i...i+2 {
            cities.px[j] = lights
            clouds.px[j] = opacity
        }
    }
    try savePNG(cities, name: "T_Earth_Night.png")
    try savePNG(clouds, name: "T_Earth_Clouds.png")

    // Store straight colour and optical density in independent channels.
    var ring = loadImage(planetDir.appendingPathComponent("saturn_ring_alpha.png"), targetW: 4096, targetH: 32)
    for i in stride(from: 0, to: ring.px.count, by: 4) {
        let coverage = Float(ring.px[i+3]) / 255
        for j in i...i+2 {
            ring.px[j] = toByte(Float(ring.px[j]) / (255 * max(0.07, coverage)))
        }
    }
    try savePNG(ring, name: "T_Saturn_Rings.png", keepAlpha: true)

    // Flood two different altimeter grids. Shorelines, shelves and exposed
    // highlands all follow terrain. The two maps use separate cloud vortices.
    let venus = world("venus_atmosphere.jpg")
    for sapphire in [true, false] {
        let terrain = sapphire ? mars : moon
        var oceanWorld = mars4k
        var weather = clouds
        for y in 0..<2048 {
            let v = (Float(y) + 0.5) / 2048
            let line = Int(v * 2880) * 5760
            let ice = smooth((abs(v-0.5) - 0.405)/0.07)
            for x in 0..<4096 {
                let u = (Float(x) + 0.5) / 4096
                let height = Float(terrain[line + Int(u*5760)]) / (sapphire ? 5600 : 9300)
                let i = (y*4096 + x)*4
                let dust = Float(mars4k.px[i])/255
                let wind = Float(venus.px[i+1])/255
                let detail = tileFBM(u, v, basePeriod: 74, octaves: 5, seed: 201)
                let level = height + 0.58*(detail-0.5) + 0.22*(dust-0.55) - (sapphire ? 0.11 : 0.075)
                let land = smooth((level+0.016)*30)
                let shoal = exp(-abs(level)*13)
                let rock = clamp01(0.46*detail + 0.5*dust + 0.23*level)
                let sea = sapphire ? SIMD3<Float>(0.018, 0.092, 0.27) : SIMD3<Float>(0.016, 0.185, 0.21)
                let shelf = sapphire ? SIMD3<Float>(0.03, 0.34, 0.46) : SIMD3<Float>(0.05, 0.41, 0.25)
                let deep = sea * (0.72 + 0.54*detail + 0.42*wind) + shelf * shoal
                let desert = sapphire ? SIMD3<Float>(1.02, 0.56, 0.37) : SIMD3<Float>(0.88, 0.47, 0.72)
                let ground = desert * (rock * 0.98) + SIMD3<Float>(0.17, 0.13, 0.08) * shoal
                let freeze = max(ice * (0.68 + 0.45*detail), smooth((level-0.78)*3))
                let color = (deep * (1-land) + ground * land) * (1-freeze) + SIMD3<Float>(0.72, 0.88, 0.93)*freeze
                oceanWorld.px[i] = toByte(color.x)
                oceanWorld.px[i+1] = toByte(color.y)
                oceanWorld.px[i+2] = toByte(color.z)
                let drift = u + (sapphire ? 0.29 : 0.64) + (wind-0.5)*0.064 + sin(v*23)*0.014
                let cloud = sampleBilinear(clouds, u: drift, v: sapphire ? 1-v : v).0
                let veil = toByte(cloud * (0.79+0.35*wind))
                for j in i...i+2 { weather.px[j] = veil }
            }
        }
        let name = sapphire ? "SiriusPrime" : "Tarymar"
        try savePNG(oceanWorld, name: "T_\(name)_Color.png")
        try savePNG(weather, name: "T_\(name)_Clouds.png")
    }
    let jupiter4k = world("jupiter.jpg")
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
}

// Keep full-resolution star and gas detail through the bake. The material
// projects plates by view direction and handles their soft angular boundaries.
func buildSky() throws {
    let plates = [
        ("weic2205a", "T_Sky_SiriusNebula", 4096),
        ("weic2212a", "T_Sky_CrimsonRift", 4096),
        ("weic2415a", "T_NebulaWisp", 4096),
        ("weic2301d", "T_Sky_EmeraldVeil", 2048),
        ("pillarsofcreation_composite", "T_Sky_SaturnGold", 2048),
        ("weic2407e", "T_Sky_SolDeep", 2048)
    ]
    for (source, name, width) in plates {
        try autoreleasepool {
            let frame = loadImage(nebulaDir.appendingPathComponent("\(source).jpg"), targetW: width, targetH: 2048)
            try savePNG(frame, name: "\(name).png")
        }
    }
    let galaxy = loadImage(planetDir.appendingPathComponent("stars_milky_way.jpg"), targetW: 8192, targetH: 4096)
    try savePNG(galaxy, name: "T_MilkyWay.png")
}

try FileManager.default.createDirectory(at: outDir, withIntermediateDirectories: true)
let selected = Set(CommandLine.arguments.dropFirst(3))
if selected.isEmpty || selected.contains("sky") { try buildSky() }
if selected.isEmpty || selected.contains("worlds") { try buildPlanets() }
if selected.isEmpty || selected.contains("effects") {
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
}
