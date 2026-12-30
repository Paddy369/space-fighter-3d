"""Generate seamless tileable 1024x1024 hard-surface hull detail normal & roughness maps for UE 5.9 capitals."""

from pathlib import Path
import sys

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "build" / "textures"


def _seamless_noise(size, freq, seed):
    """Bilinear periodic value noise tiled seamlessly across [0, size)."""
    rng = np.random.default_rng(seed)
    grid = rng.random((freq, freq), dtype=np.float32)
    y = np.linspace(0, freq, size, endpoint=False, dtype=np.float32)
    x = np.linspace(0, freq, size, endpoint=False, dtype=np.float32)
    yi = np.floor(y).astype(np.int32)
    xi = np.floor(x).astype(np.int32)
    yf = y - yi
    xf = x - xi
    # Smoothstep
    yf = yf * yf * (3.0 - 2.0 * yf)
    xf = xf * xf * (3.0 - 2.0 * xf)
    y0 = yi % freq
    y1 = (yi + 1) % freq
    x0 = xi % freq
    x1 = (xi + 1) % freq
    v00 = grid[y0[:, None], x0[None, :]]
    v10 = grid[y0[:, None], x1[None, :]]
    v01 = grid[y1[:, None], x0[None, :]]
    v11 = grid[y1[:, None], x1[None, :]]
    top = v00 * (1.0 - xf[None, :]) + v10 * xf[None, :]
    bot = v01 * (1.0 - xf[None, :]) + v11 * xf[None, :]
    return top * (1.0 - yf[:, None]) + bot * yf[:, None]


def build_detail_maps(size=1024):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    height = np.zeros((size, size), dtype=np.float32)
    groove_mask = np.zeros((size, size), dtype=np.float32)
    edge_wear = np.zeros((size, size), dtype=np.float32)

    # Hierarchical armor panel grid (all counts divide size evenly => 100% seamless wrap).
    yy, xx = np.mgrid[0:size, 0:size]
    major_rows = [0, 256, 512, 768]
    major_cols = [0, 256, 512, 768]

    # Subtle per-panel base height variation
    rng = np.random.default_rng(7)
    for r in range(len(major_rows)):
        y0 = major_rows[r]
        y1 = major_rows[(r + 1) % len(major_rows)] if r + 1 < len(major_rows) else size
        for c in range(len(major_cols)):
            x0 = major_cols[c]
            x1 = major_cols[(c + 1) % len(major_cols)] if c + 1 < len(major_cols) else size
            height[y0:y1, x0:x1] = rng.uniform(-0.08, 0.08)

    def carve_line_h(y_pos, x0, x1, half_w=3, depth=0.65):
        for dy in range(-half_w - 2, half_w + 3):
            y = (y_pos + dy) % size
            d = abs(dy)
            if d <= half_w:
                t = 1.0 - (d / max(half_w + 0.5, 1.0)) * 0.25
                height[y, x0:x1] = np.minimum(height[y, x0:x1], -depth * t)
                groove_mask[y, x0:x1] = np.maximum(groove_mask[y, x0:x1], t)
            else:
                edge_wear[y, x0:x1] = np.maximum(edge_wear[y, x0:x1], 0.55)

    def carve_line_v(x_pos, y0, y1, half_w=3, depth=0.65):
        for dx in range(-half_w - 2, half_w + 3):
            x = (x_pos + dx) % size
            d = abs(dx)
            if d <= half_w:
                t = 1.0 - (d / max(half_w + 0.5, 1.0)) * 0.25
                height[y0:y1, x] = np.minimum(height[y0:y1, x], -depth * t)
                groove_mask[y0:y1, x] = np.maximum(groove_mask[y0:y1, x], t)
            else:
                edge_wear[y0:y1, x] = np.maximum(edge_wear[y0:y1, x], 0.55)

    # Major seams
    for y in major_rows:
        carve_line_h(y, 0, size, half_w=3, depth=0.72)
    for x in major_cols:
        carve_line_v(x, 0, size, half_w=3, depth=0.72)

    # Staggered secondary panel subdivisions + inspection hatches
    for r, y0 in enumerate(major_rows):
        mid_x = 128 + (r % 2) * 128
        for c in range(len(major_cols)):
            vx = (major_cols[c] + mid_x) % size
            carve_line_v(vx, y0, y0 + 256, half_w=2, depth=0.45)
        if r % 2 == 0:
            carve_line_h(y0 + 128, 0, 512, half_w=2, depth=0.40)
            carve_line_h(y0 + 96, 512, size, half_w=2, depth=0.40)
        else:
            carve_line_h(y0 + 160, 0, 768, half_w=2, depth=0.40)

    # Micro-rivets along major panel borders (periodic)
    rivet_r = 2.6
    for y in major_rows:
        for offset in (-11, 11):
            ry = (y + offset) % size
            for x in range(16, size, 32):
                for dy in range(-3, 4):
                    for dx in range(-3, 4):
                        dist2 = dx * dx + dy * dy
                        if dist2 <= rivet_r * rivet_r:
                            val = -0.32 * (1.0 - np.sqrt(dist2) / rivet_r)
                            height[(ry + dy) % size, (x + dx) % size] += val
                            groove_mask[(ry + dy) % size, (x + dx) % size] = np.maximum(
                                groove_mask[(ry + dy) % size, (x + dx) % size], 0.35
                            )

    # Brushed-alloy anisotropic micro-grain + subtle surface weathering
    grain_x = _seamless_noise(size, 64, 11)
    grain_y = _seamless_noise(size, 16, 23)
    brushed = (grain_x * 0.65 + grain_y * 0.35 - 0.5) * 0.09
    micro = (_seamless_noise(size, 128, 37) - 0.5) * 0.06
    height += brushed + micro

    # Seamless periodic Sobel gradients -> OpenGL/tangent-space normal map (flip Y for Unreal convention later or keep +Y? UE uses -Y DirectX, flip G on export!)
    hx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5
    hy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5
    strength = 4.2
    nx = -hx * strength
    ny = hy * strength  # DirectX/UE normal green-down convention
    nz = np.ones_like(height)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    nrm_rgb = np.stack([
        (nx * inv_len * 0.5 + 0.5),
        (ny * inv_len * 0.5 + 0.5),
        (nz * inv_len * 0.5 + 0.5),
    ], axis=-1)
    nrm_path = OUT_DIR / "T_HullDetail_Normal.png"
    Image.fromarray(np.clip(nrm_rgb * 255.0, 0, 255).astype(np.uint8), mode="RGB").save(nrm_path, format="PNG")

    # Neutral-centered linear roughness modulation map (0.5 = no change; >0.5 rougher grooves, <0.5 shinier bevel wear)
    wear_noise = _seamless_noise(size, 32, 53)
    rough = 0.50 + groove_mask * 0.32 - edge_wear * 0.14 + (wear_noise - 0.5) * 0.18 + brushed * 0.45
    rgh_u8 = np.clip(rough * 255.0, 0, 255).astype(np.uint8)
    rgh_path = OUT_DIR / "T_HullDetail_Roughness.png"
    Image.fromarray(np.stack([rgh_u8, rgh_u8, rgh_u8], axis=-1), mode="RGB").save(rgh_path, format="PNG")

    print(f"Wrote {nrm_path} ({size}x{size})")
    print(f"Wrote {rgh_path} ({size}x{size})")


if __name__ == "__main__":
    build_detail_maps(int(sys.argv[1]) if len(sys.argv) > 1 else 1024)
