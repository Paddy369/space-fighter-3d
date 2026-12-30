"""Prepare and validate flat-neutral multi-view Stage 1 orthographic images for Rodin Gen-2."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
AI_DIR = ROOT / "build" / "ai_ships"
VENV_PY = ROOT / "build" / "tools" / "trellis-silicon" / ".venv" / "bin" / "python"

BG_RGB = (234, 234, 234)  # #EAEAEA

try:
    import numpy as np
    from PIL import Image
    HAS_PIL = True
except ImportError:
    HAS_PIL = False


def load_rgb(path: Path):
    img = Image.open(path).convert("RGB")
    return np.asarray(img, dtype=np.uint8)


def validate_stage1_border(path: Path, strip: int = 12, min_mean: float = 200.0, max_spread: float = 14.0, max_std: float = 18.0):
    """Fail if an image has dark space, asteroids, gradients, or noisy borders."""
    if not HAS_PIL:
        if VENV_PY.is_file():
            out = subprocess.check_output(
                [
                    str(VENV_PY), "-c",
                    "import json, sys; sys.path.insert(0, sys.argv[1]); "
                    "from pathlib import Path; from prep_stage1_views import validate_stage1_border; "
                    "print(json.dumps(validate_stage1_border(Path(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]), float(sys.argv[6]))))",
                    str(Path(__file__).resolve().parent), str(path), str(strip), str(min_mean), str(max_spread), str(max_std),
                ],
                text=True,
            )
            return json.loads(out.strip())
        raise RuntimeError("Pillow/NumPy required to validate Stage 1 images.")
    arr = load_rgb(path).astype(np.float32)
    h, w, _ = arr.shape
    s = min(strip, max(1, h // 10), max(1, w // 10))
    border = np.concatenate([
        arr[:s, :, :].reshape(-1, 3),
        arr[-s:, :, :].reshape(-1, 3),
        arr[:, :s, :].reshape(-1, 3),
        arr[:, -s:, :].reshape(-1, 3),
    ], axis=0)
    mean_rgb = border.mean(axis=0)
    overall_mean = float(mean_rgb.mean())
    spread = float(mean_rgb.max() - mean_rgb.min())
    std = float(border.std())
    ok = (overall_mean >= min_mean) and (spread <= max_spread) and (std <= max_std)
    return {
        "path": str(path),
        "size": [w, h],
        "border_mean_rgb": [round(float(v), 1) for v in mean_rgb],
        "border_mean": round(overall_mean, 1),
        "border_channel_spread": round(spread, 1),
        "border_std": round(std, 1),
        "ok": ok,
    }


def _crop_and_pad_square(tile: Image.Image, target_size: int = 1024, fill_ratio: float = 0.84, bg_rgb=BG_RGB) -> Image.Image:
    """Detect foreground against border bg color, tightly crop, and pad centered onto a flat neutral square."""
    arr = np.asarray(tile.convert("RGB"), dtype=np.float32)
    h, w, _ = arr.shape
    s = min(10, max(2, h // 16), max(2, w // 16))
    border = np.concatenate([
        arr[:s, :, :].reshape(-1, 3),
        arr[-s:, :, :].reshape(-1, 3),
        arr[:, :s, :].reshape(-1, 3),
        arr[:, -s:, :].reshape(-1, 3),
    ], axis=0)
    bg_est = np.median(border, axis=0)
    diff = np.linalg.norm(arr - bg_est[None, None, :], axis=2)
    mask = diff > 14.0

    # Replace near-background pixels smoothly outside the ship silhouette to exact #EAEAEA
    ys, xs = np.where(mask)
    if len(xs) == 0:
        raise RuntimeError("Empty tile — no foreground ship detected.")
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    y0, y1 = int(ys.min()), int(ys.max()) + 1

    # Add a tiny safety margin around the raw bounding box before scaling
    pad_px = max(8, int(max(x1 - x0, y1 - y0) * 0.03))
    x0 = max(0, x0 - pad_px)
    y0 = max(0, y0 - pad_px)
    x1 = min(w, x1 + pad_px)
    y1 = min(h, y1 + pad_px)

    # Normalize flat background color toward exact #EAEAEA using soft threshold ramp
    out_arr = arr.copy()
    alpha = np.clip((diff - 8.0) / 10.0, 0.0, 1.0)[:, :, None]
    target_bg = np.array(bg_rgb, dtype=np.float32)[None, None, :]
    out_arr = out_arr * alpha + target_bg * (1.0 - alpha)
    cleaned = Image.fromarray(np.clip(out_arr, 0, 255).astype(np.uint8), mode="RGB").crop((x0, y0, x1, y1))

    cw, ch = cleaned.size
    max_inner = int(target_size * fill_ratio)
    scale = max_inner / float(max(cw, ch))
    nw = max(1, int(round(cw * scale)))
    nh = max(1, int(round(ch * scale)))
    resized = cleaned.resize((nw, nh), Image.Resampling.LANCZOS)

    canvas = Image.new("RGB", (target_size, target_size), bg_rgb)
    ox = (target_size - nw) // 2
    oy = (target_size - nh) // 2
    canvas.paste(resized, (ox, oy))
    return canvas


def _find_split_valley(arr: np.ndarray, axis: int) -> int:
    """Find the cleanest blank background row (axis=0) or column (axis=1) separating the 2x2 grid."""
    h, w, _ = arr.shape
    border = np.concatenate([
        arr[:8, :, :].reshape(-1, 3),
        arr[-8:, :, :].reshape(-1, 3),
        arr[:, :8, :].reshape(-1, 3),
        arr[:, -8:, :].reshape(-1, 3),
    ], axis=0)
    bg_est = np.median(border, axis=0)
    fg = (np.linalg.norm(arr - bg_est[None, None, :], axis=2) > 14.0).astype(np.float32)
    counts = fg.sum(axis=1 if axis == 0 else 0)
    length = h if axis == 0 else w
    lo, hi = int(length * 0.35), int(length * 0.72)
    window = counts[lo:hi]
    min_val = window.min()
    # Center of the widest completely empty (or minimal) gutter band
    band = np.where(window <= max(min_val, 2.0))[0]
    if len(band) > 0:
        return lo + int(round(band.mean()))
    return lo + int(np.argmin(window))


def split_turnaround(
    ship_key: str,
    turnaround_path: Path | None = None,
    out_dir: Path | None = None,
    size: int = 1024,
    layout: str = "top_bottom_side_front",
    include_3q: bool = False,
):
    ship_dir = AI_DIR / ship_key
    src = turnaround_path or (ship_dir / "stage1_turnaround.png")
    if not src.is_file():
        raise FileNotFoundError(f"Missing turnaround sheet: {src}")
    dest = out_dir or (ship_dir / "stage1_views")
    dest.mkdir(parents=True, exist_ok=True)

    img = Image.open(src).convert("RGB")
    arr = np.asarray(img, dtype=np.float32)
    w, h = img.size
    mx = _find_split_valley(arr, axis=1)
    my = _find_split_valley(arr, axis=0)
    print(f"Detected turnaround gutters at x={mx}/{w}, y={my}/{h} (layout={layout})")
    br_name = "front" if layout == "top_bottom_side_front" else "rear"
    quads = {
        "top": (0, 0, mx, my),
        "bottom": (mx, 0, w, my),
        "side": (0, my, mx, h),
        br_name: (mx, my, w, h),
    }
    saved = {}
    for name, box in quads.items():
        tile = img.crop(box)
        out = _crop_and_pad_square(tile, target_size=size, fill_ratio=0.84)
        out_path = dest / f"{name}.png"
        out.save(out_path, format="PNG")
        res = validate_stage1_border(out_path)
        print(f"Wrote {out_path} ({res['size'][0]}x{res['size'][1]}, border_mean={res['border_mean']}, std={res['border_std']}, ok={res['ok']})")
        if not res["ok"]:
            raise RuntimeError(f"Stage 1 border validation failed for {out_path}: {res}")
        saved[name] = out_path
    if include_3q:
        clean_src = ship_dir / "stage1_clean.png"
        saved["three_quarter"] = pad_single_view(clean_src, dest / "three_quarter.png", size=size)
    return saved


def pad_single_view(src: Path, out_path: Path, size: int = 1024):
    if not src.is_file():
        raise FileNotFoundError(f"Missing source view: {src}")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.open(src).convert("RGB")
    out = _crop_and_pad_square(img, target_size=size, fill_ratio=0.84)
    out.save(out_path, format="PNG")
    res = validate_stage1_border(out_path)
    print(f"Wrote {out_path} ({res['size'][0]}x{res['size'][1]}, border_mean={res['border_mean']}, std={res['border_std']}, ok={res['ok']})")
    if not res["ok"]:
        raise RuntimeError(f"Stage 1 border validation failed for {out_path}: {res}")
    return out_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ship", required=True)
    parser.add_argument("--turnaround", type=Path, default=None)
    parser.add_argument("--front", type=Path, default=None, help="Optional single front image to pad into stage1_views/front.png")
    parser.add_argument("--three-quarter", type=Path, default=None, help="Optional single 3/4 image to pad into stage1_views/three_quarter.png")
    parser.add_argument("--layout", choices=("top_bottom_side_front", "top_bottom_side_rear"), default="top_bottom_side_front")
    parser.add_argument("--include-3q", action="store_true", help="Also pad stage1_clean.png into stage1_views/three_quarter.png")
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--size", type=int, default=1024)
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args()

    dest = args.out or (AI_DIR / args.ship / "stage1_views")
    if args.validate_only:
        files = sorted(dest.glob("*.png"))
        if not files:
            raise SystemExit(f"No PNGs found in {dest}")
        failed = False
        for f in files:
            res = validate_stage1_border(f)
            print(f"{'OK  ' if res['ok'] else 'FAIL'} {f.name:18s} mean={res['border_mean']} spread={res['border_channel_spread']} std={res['border_std']}")
            if not res["ok"]:
                failed = True
        if failed:
            raise SystemExit(1)
        return

    if args.front:
        pad_single_view(args.front.resolve(), dest / "front.png", size=args.size)
    elif args.three_quarter:
        pad_single_view(args.three_quarter.resolve(), dest / "three_quarter.png", size=args.size)
    else:
        split_turnaround(
            args.ship,
            args.turnaround,
            dest,
            size=args.size,
            layout=args.layout,
            include_3q=args.include_3q,
        )


if __name__ == "__main__":
    main()
