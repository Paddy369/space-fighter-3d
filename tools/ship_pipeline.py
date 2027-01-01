"""Unified 4-stage AI ship pipeline orchestrator for Space Fighter 3D.

Option A (default): 5-view delighted orthographics -> Hyper3D Rodin Gen-2 (multi-view Quad+PBR)
-> non-destructive Blender 5.2 game prep -> strict QA gates & contact sheet -> UE 5.9 import.
Legacy local TRELLIS.2 backend remains available via --backend trellis for comparison.
"""

import argparse
import json
import mimetypes
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATHS = (
    ROOT / "images" / "alien_renders" / "manifest.json",
    ROOT / "images" / "terrans_renders" / "manifest.json",
)
TRELLIS_DIR = ROOT / "build" / "tools" / "trellis-silicon"
TRELLIS_BIN = TRELLIS_DIR / ".venv" / "bin" / "trellis-silicon"
BLENDER_PY = Path("/Applications/Blender.app/Contents/Resources/5.2/python/bin/python3.13")
DINOV3_REPO = "facebook/dinov3-vitl16-pretrain-lvd1689m"
DINOV3_LOCAL = ROOT / "build" / "models" / "dinov3-vitl16"

RODIN_API_BASE = "https://api.hyper3d.com/api/v2"
VIEW_ORDER = ("three_quarter", "front", "top", "bottom", "side", "rear")

sys.path.insert(0, str(ROOT / "tools"))
from prep_stage1_views import validate_stage1_border  # noqa: E402


def load_manifest():
    merged = {"ships": {}}
    for mp in MANIFEST_PATHS:
        if mp.is_file():
            data = json.loads(mp.read_text(encoding="utf-8"))
            merged["ships"].update(data.get("ships", {}))
    return merged


def check_dinov3_access():
    if (DINOV3_LOCAL / "config.json").is_file():
        return True, f"local ({DINOV3_LOCAL})"
    tok_path = Path.home() / ".cache" / "huggingface" / "token"
    token = os.getenv("HF_TOKEN") or (tok_path.read_text(encoding="utf-8").strip() if tok_path.exists() else "")
    url = f"https://huggingface.co/{DINOV3_REPO}/resolve/main/config.json"
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status == 200, f"HTTP {resp.status}"
    except urllib.error.HTTPError as e:
        return False, f"HTTP {e.code} {e.reason}"
    except Exception as e:
        return False, str(e)


def run_cmd(cmd, env=None, label=None):
    if label:
        print(f"\n==> {label}", flush=True)
    print(" ", " ".join(str(c) for c in cmd), flush=True)
    res = subprocess.run([str(c) for c in cmd], env=env)
    if res.returncode != 0:
        raise SystemExit(f"Step failed ({res.returncode}): {label or cmd[0]}")


def ship_dir(key):
    return ROOT / "build" / "ai_ships" / key


def collect_stage1_views(key):
    d = ship_dir(key)
    vdir = d / "stage1_views"
    views = []
    if vdir.is_dir():
        for name in VIEW_ORDER:
            p = vdir / f"{name}.png"
            if p.is_file():
                views.append(p)
        for p in sorted(vdir.glob("*.png")):
            if p not in views and len(views) < 5:
                views.append(p)
    if views:
        return views[:5], True
    clean = d / "stage1_clean.png"
    if clean.is_file():
        return [clean], False
    return [], False


def validate_stage1_images(key):
    views, is_multiview = collect_stage1_views(key)
    if not views:
        raise SystemExit(f"Missing Stage 1 images for {key}. Populate {ship_dir(key) / 'stage1_views'} first.")
    if not is_multiview:
        print(f"WARNING: {key} has no stage1_views/ multi-view pack; falling back to single stage1_clean.png", flush=True)
    results = []
    failed = []
    for p in views:
        res = validate_stage1_border(p)
        results.append(res)
        if not res["ok"]:
            failed.append(res)
    if failed:
        lines = [f"Stage 1 border validation FAILED for {key} (must be flat light-neutral studio gray):"]
        for r in failed:
            lines.append(
                f"  - {r['path']}: mean={r['border_mean']} rgb={r['border_mean_rgb']} "
                f"spread={r['border_channel_spread']} std={r['border_std']}"
            )
        raise SystemExit("\n".join(lines))
    return views, results


def _build_multipart_body(fields, file_items):
    """Build multipart/form-data payload using stdlib only."""
    boundary = f"----SpaceFighterRodin{uuid.uuid4().hex}"
    chunks = []
    for name, value in fields:
        chunks.append(f"--{boundary}\r\n".encode("utf-8"))
        chunks.append(f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode("utf-8"))
        chunks.append(f"{value}\r\n".encode("utf-8"))
    for field_name, path in file_items:
        ctype = mimetypes.guess_type(str(path))[0] or "image/png"
        data = path.read_bytes()
        chunks.append(f"--{boundary}\r\n".encode("utf-8"))
        chunks.append(
            f'Content-Disposition: form-data; name="{field_name}"; filename="{path.name}"\r\n'.encode("utf-8")
        )
        chunks.append(f"Content-Type: {ctype}\r\n\r\n".encode("utf-8"))
        chunks.append(data)
        chunks.append(b"\r\n")
    chunks.append(f"--{boundary}--\r\n".encode("utf-8"))
    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"


def _http_json(url, payload, api_key, timeout=60):
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def run_stage2_rodin(key, args):
    views, _ = validate_stage1_images(key)
    api_key = os.getenv("HYPER3D_API_KEY") or os.getenv("RODIN_API_KEY") or ""
    if not api_key:
        d = ship_dir(key)
        raise SystemExit(
            "\nBLOCKED: Hyper3D Rodin API key is not set (checked HYPER3D_API_KEY and RODIN_API_KEY).\n"
            f"Stage 1 multi-view pack validated ({len(views)} view(s)): {[p.name for p in views]}\n\n"
            "Option 1 — Run via API:\n"
            f"  export HYPER3D_API_KEY=<your-key>\n"
            f"  python3 tools/ship_pipeline.py --ship {key} --stage all --backend rodin\n\n"
            "Option 2 — Manual upload (Rodin Gen-2, Quad, PBR, GLB):\n"
            f"  Upload {d / 'stage1_views'}/*.png, save the GLB to:\n"
            f"    {d / 'stage2_rodin.glb'}\n"
            "  then run:\n"
            f"    python3 tools/ship_pipeline.py --ship {key} --stage stage3 --input {d / 'stage2_rodin.glb'}\n"
            f"    python3 tools/ship_pipeline.py --ship {key} --stage qa\n"
            f"    python3 tools/ship_pipeline.py --ship {key} --stage verify"
        )

    d = ship_dir(key)
    fields = [
        ("tier", args.rodin_tier),
        ("mesh_mode", args.rodin_mesh_mode),
        ("material", args.rodin_material),
        ("geometry_file_format", "glb"),
    ]
    if len(views) > 1:
        fields.append(("condition_mode", "concat"))
    file_items = [("images", p) for p in views]

    body, content_type = _build_multipart_body(fields, file_items)
    print(f"\n==> Stage 2 (Hyper3D Rodin {args.rodin_tier}, {args.rodin_mesh_mode}, {args.rodin_material}) -> {len(views)} view(s)", flush=True)
    for p in views:
        print(f"    view: {p}", flush=True)

    req = urllib.request.Request(
        f"{RODIN_API_BASE}/rodin",
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": content_type,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            submit_res = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")
        raise SystemExit(f"Rodin submit failed (HTTP {e.code}): {err_body}")

    task_uuid = submit_res.get("uuid") or submit_res.get("task_uuid")
    sub_key = (submit_res.get("jobs") or {}).get("subscription_key") or submit_res.get("subscription_key")
    if not task_uuid or not sub_key:
        raise SystemExit(f"Unexpected Rodin submit response: {json.dumps(submit_res, indent=2)}")
    print(f"  Submitted task_uuid={task_uuid}", flush=True)

    deadline = time.time() + 900
    while True:
        time.sleep(5)
        try:
            st = _http_json(f"{RODIN_API_BASE}/status", {"subscription_key": sub_key}, api_key)
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="replace")
            raise SystemExit(f"Rodin status failed (HTTP {e.code}): {err_body}")
        jobs = st.get("jobs") or []
        statuses = [j.get("status", "?") for j in jobs]
        print(f"  Status: {statuses}", flush=True)
        if any(s in ("Failed", "Error", "Cancelled") for s in statuses):
            raise SystemExit(f"Rodin generation failed: {json.dumps(st, indent=2)}")
        if jobs and all(s == "Done" for s in statuses):
            break
        if time.time() > deadline:
            raise SystemExit(f"Rodin generation timed out after 15 minutes (last={statuses})")

    try:
        dl = _http_json(f"{RODIN_API_BASE}/download", {"task_uuid": task_uuid}, api_key)
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")
        raise SystemExit(f"Rodin download lookup failed (HTTP {e.code}): {err_body}")

    entries = dl.get("list") or []
    glb_entry = next((item for item in entries if str(item.get("name", "")).lower().endswith(".glb")), None)
    if not glb_entry or not glb_entry.get("url"):
        raise SystemExit(f"No .glb file in Rodin download response: {json.dumps(dl, indent=2)}")

    rodin_glb = d / "stage2_rodin.glb"
    raw_glb = d / "stage2_raw.glb"
    print(f"  Downloading {glb_entry['name']} -> {rodin_glb}", flush=True)
    with urllib.request.urlopen(glb_entry["url"], timeout=300) as resp:
        rodin_glb.write_bytes(resp.read())
    shutil.copy2(rodin_glb, raw_glb)

    meta = {
        "backend": "rodin",
        "tier": args.rodin_tier,
        "mesh_mode": args.rodin_mesh_mode,
        "material": args.rodin_material,
        "task_uuid": task_uuid,
        "views": [str(p) for p in views],
        "download_list": entries,
    }
    (d / "stage2_rodin.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(f"  Saved {rodin_glb} ({rodin_glb.stat().st_size:,} bytes)", flush=True)


def run_stage2_trellis(key, quality="1024_cascade", tex_size=2048, seed=42):
    validate_stage1_images(key)
    d = ship_dir(key)
    src = d / "stage1_clean.png"
    if not src.is_file():
        raise SystemExit(f"Missing Stage 1 input: {src}. Generate stage1_clean.png first.")
    if not TRELLIS_BIN.is_file():
        raise SystemExit(f"trellis-silicon not installed at {TRELLIS_BIN}")

    ok, msg = check_dinov3_access()
    if not ok:
        raise SystemExit(f"BLOCKED: HuggingFace access to {DINOV3_REPO} returned {msg}.")

    out_stem = d / "stage2_raw"
    out_glb = d / "stage2_raw.glb"
    env = dict(os.environ)
    if (DINOV3_LOCAL / "config.json").is_file():
        env["DINOV3_LOCAL_DIR"] = str(DINOV3_LOCAL)
    if quality == "1024_cascade":
        env["BAKE_MAX_FACES"] = "400000"
    run_cmd(
        [
            TRELLIS_BIN,
            src,
            "--output", out_stem,
            "--pipeline-type", quality,
            "--texture-size", str(tex_size),
            "--seed", str(seed),
            "--color-match",
        ],
        env=env,
        label=f"Stage 2 (legacy TRELLIS.2 {quality}) -> {out_glb.name}",
    )


def run_stage3(key, info, args):
    d = ship_dir(key)
    if args.input:
        raw = args.input
    elif (d / "stage2_rodin.glb").is_file():
        raw = d / "stage2_rodin.glb"
    else:
        raw = d / "stage2_raw.glb"
    if not raw.is_file():
        raise SystemExit(f"Missing Stage 2 GLB: {raw}")
    yaw = info.get("yaw_deg", 90.0) if args.yaw is None else args.yaw
    default_tex = info.get("tex_size", 4096 if info["length_m"] < 50 else 2048)
    tex_size = args.tex_size or default_tex
    cmd = [
        "blender", "-b", "--factory-startup", "--python-exit-code", "1",
        "--python", ROOT / "blender" / "process_ai_ship.py",
        "--",
        "--ship", key,
        "--input", raw,
        "--out", d,
        "--target-tris", str(args.target_tris or info["lod0_target_tris"]),
        "--lod1-tris", str(args.lod1_tris or info["lod1_target_tris"]),
        "--mirror-side", args.mirror_side or info.get("mirror_side", "pos"),
        "--yaw", str(yaw),
        "--pitch", str(args.pitch),
        "--roll", str(args.roll),
        "--tex-size", str(tex_size),
    ]
    if args.legacy_kitbash:
        cmd.append("--legacy-kitbash")
    if args.allow_qa_fail:
        cmd.append("--allow-gate-fail")
    if args.promote:
        cmd.append("--promote")
    run_cmd(cmd, label=f"Stage 3 (clean UV/PBR/normals/publish) -> {key} ({raw.name}, {tex_size}px)")


def run_pbr(key, tex_size=4096):
    d = ship_dir(key)
    blend = d / f"{key}.blend"
    if not blend.is_file():
        raise SystemExit(f"Missing processed blend: {blend}")
    cmd = [
        "blender", "-b", "--factory-startup", "--python-exit-code", "1",
        "--python", ROOT / "blender" / "procedural_pbr.py",
        "--",
        "--ship", key,
        "--tex-size", str(tex_size),
    ]
    run_cmd(cmd, label=f"Procedural PBR bake ({tex_size}px) -> {key}")


def run_inspect(key, max_spike_pct=15.0):
    d = ship_dir(key)
    blend = d / f"{key}.blend"
    insp_dir = d / "inspect"
    if not blend.is_file():
        raise SystemExit(f"Missing processed blend: {blend}")
    cmd = [
        "blender", "-b", "--factory-startup", "--python-exit-code", "1",
        "--python", ROOT / "blender" / "inspect_artifacts.py",
        "--",
        "--blend", blend,
        "--out", insp_dir,
        "--ship", key,
        "--max-spike-pct", str(max_spike_pct),
    ]
    run_cmd(cmd, label=f"Artifact inspect (clay orthos + 6-zone close-ups + audit) -> {insp_dir}")


def run_qa(key, allow_fail=False):
    d = ship_dir(key)
    blend = d / f"{key}.blend"
    qa_dir = d / "qa"
    pub = ROOT / "build" / "published" / key
    if not blend.is_file():
        raise SystemExit(f"Missing processed blend: {blend}")
    cmd = [
        "blender", "-b", "--factory-startup", "--python-exit-code", "1",
        "--python", ROOT / "blender" / "qa_render.py",
        "--",
        "--blend", blend,
        "--out", qa_dir,
        "--published", pub,
    ]
    if allow_fail:
        cmd.append("--allow-fail")
    run_cmd(cmd, label=f"Stage 4 (lookdev QA renders, hard gates & contact sheet) -> {qa_dir}")


def run_verify(key, all_ships=False):
    pub_root = ROOT / "build" / "published"
    pub = pub_root / key
    if not (pub / "ship.json").is_file():
        raise SystemExit(f"Missing published ship.json: {pub}")
    cmd = [BLENDER_PY, ROOT / "blender" / "verify.py", "--root", pub_root]
    if not all_ships:
        cmd.extend(["--ship", key])
    run_cmd(cmd, label=f"GLB integrity verify -> {pub if not all_ships else pub_root}")
    report_path = ship_dir(key) / "qa" / "qa_report.json"
    if report_path.is_file():
        rep = json.loads(report_path.read_text(encoding="utf-8"))
        rep["verify_glb_passed"] = True
        report_path.write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")


def run_ue_import(key, length_m):
    pub_root = ROOT / "build" / "published"
    run_cmd(
        [
            sys.executable, ROOT / "tools" / "run_unreal.py",
            ROOT / "unreal" / "import_fleet.py",
            "--env", f"SF_IMPORT_SOURCE={pub_root}",
            "--env", f"SF_IMPORT_SHIP={key}",
            "--expect", "Fleet import complete for 1 ships",
        ],
        label=f"UE 5.9 import -> {key}",
    )
    run_cmd(
        [
            sys.executable, ROOT / "tools" / "run_unreal.py",
            ROOT / "unreal" / "fix_ship_materials.py",
            "--expect", "Disabled Nanite on",
        ],
        label="Disable Nanite on ship meshes",
    )
    if length_m >= 50:
        run_cmd(
            [
                sys.executable, ROOT / "tools" / "run_unreal.py",
                ROOT / "unreal" / "apply_capital_detail.py",
                "--env", f"SF_CAPITAL_SHIP={key}",
                "--expect", f"Applied capital detail shader to {key}",
            ],
            label=f"Apply UE 5.9 capital detail shader -> {key}",
        )


def print_status(manifest):
    rodin_set = bool(os.getenv("HYPER3D_API_KEY") or os.getenv("RODIN_API_KEY"))
    ok, msg = check_dinov3_access()
    print(f"Hyper3D Rodin API key:     {'SET' if rodin_set else 'unset (set HYPER3D_API_KEY)'}")
    print(f"Legacy TRELLIS-Silicon:    {TRELLIS_BIN.is_file()} (DINOv3: {ok}, {msg})")
    print(f"\n{'Ship':11s} {'S1_MV':>5s} {'S2_SRC':>7s} {'S3':>3s} {'QA':>4s} {'VER':>4s} {'PUB':>4s}")
    for key in manifest["ships"]:
        d = ship_dir(key)
        views, is_mv = collect_stage1_views(key)
        s1_mv = f"{len(views)}v" if is_mv else ("1c" if views else "-")
        if (
            (d / "stage2_rodin.glb").is_file()
            or (d / "stage2_rodin_fbx" / "base_basic_pbr.fbx").is_file()
            or (d / "stage2_rodin_fbx" / "lod_basic_pbr.fbx").is_file()
        ):
            s2 = "rodin"
        elif (d / "stage2_raw.glb").is_file():
            s2 = "trellis"
        else:
            s2 = "-"
        s3 = "Y" if (d / f"{key}.blend").is_file() else "-"
        qa_path = d / "qa" / "qa_report.json"
        qa = "-"
        ver = "-"
        if qa_path.is_file():
            try:
                rep = json.loads(qa_path.read_text(encoding="utf-8"))
                qa = "PASS" if rep.get("checks_passed") else "FAIL"
                ver = "OK" if rep.get("verify_glb_passed") else "-"
            except Exception:
                qa = "ERR"
        pub = "Y" if (ROOT / "build" / "published" / key / "ship.json").is_file() else "-"
        print(f"{key:11s} {s1_mv:>5s} {s2:>7s} {s3:>3s} {qa:>4s} {ver:>4s} {pub:>4s}")


def main():
    manifest = load_manifest()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ship", choices=sorted(manifest["ships"]), default=None)
    parser.add_argument("--stage", choices=("status", "stage2", "stage3", "pbr", "inspect", "qa", "verify", "ue", "all"), default="status")
    parser.add_argument("--backend", choices=("rodin", "trellis"), default="rodin")
    parser.add_argument("--rodin-tier", default="Gen-2")
    parser.add_argument("--rodin-mesh-mode", choices=("Quad", "Raw"), default="Quad")
    parser.add_argument("--rodin-material", default="PBR")
    parser.add_argument("--quality", choices=("512", "1024_cascade"), default="1024_cascade")
    parser.add_argument("--tex-size", type=int, default=None)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--input", type=Path, default=None, help="Override raw GLB input for stage3")
    parser.add_argument("--target-tris", type=int, default=None)
    parser.add_argument("--lod1-tris", type=int, default=None)
    parser.add_argument("--mirror-side", choices=("pos", "neg", "none"), default=None)
    parser.add_argument("--yaw", type=float, default=None)
    parser.add_argument("--pitch", type=float, default=0.0)
    parser.add_argument("--roll", type=float, default=0.0)
    parser.add_argument("--legacy-kitbash", action="store_true", help="Enable deprecated procedural primitive overlays")
    parser.add_argument("--allow-qa-fail", action="store_true", help="Write QA report without exiting non-zero on gate failure")
    parser.add_argument("--verify-all", action="store_true")
    parser.add_argument("--promote", action="store_true")
    args = parser.parse_args()

    if args.stage == "status":
        print_status(manifest)
        return
    if not args.ship:
        parser.error("--ship is required for stages other than status")

    info = manifest["ships"][args.ship]
    if args.stage in ("stage2", "all"):
        if args.backend == "rodin":
            run_stage2_rodin(args.ship, args)
        else:
            run_stage2_trellis(args.ship, quality=args.quality, tex_size=args.tex_size or 2048, seed=args.seed)
    if args.stage in ("stage3", "all"):
        run_stage3(args.ship, info, args)
    if args.stage == "pbr":
        run_pbr(args.ship, tex_size=args.tex_size or 4096)
    if args.stage == "inspect":
        run_inspect(args.ship)
    if args.stage in ("qa", "all"):
        run_qa(args.ship, allow_fail=args.allow_qa_fail)
    if args.stage in ("verify", "all"):
        run_verify(args.ship, all_ships=args.verify_all)
    if args.stage == "ue":
        run_ue_import(args.ship, info["length_m"])


if __name__ == "__main__":
    main()
