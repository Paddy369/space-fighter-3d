"""Automated visual + telemetry self-review runner for Space Fighter 3D (UE 5.9)."""

import argparse
from array import array
import json
import math
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import time
import wave
import zlib


ROOT = Path(__file__).resolve().parents[1]
UPROJECT = ROOT / "unreal" / "SpaceFighter" / "SpaceFighter.uproject"

SUITES = {
    "core": (
        "01_m1_cutscene_sirius.png",
        "02_m1_cutscene_clash.png",
        "03_m1_combat_tactical.png",
        "04_m1_combat_chase.png",
        "05_m2_gathering.png",
        "06_m3_systems_edge.png",
        "07_hero_closeup.png",
    ),
    "campaign": (
        "01_m4_transport_alley.png",
        "02_m5_siege_lines.png",
        "03_m6_desperate_times.png",
        "04_m7_starbase_69.png",
        "05_m8_carrier_battle.png",
        "06_m9_god_of_war.png",
        "07_m10_apocalypse_now.png",
        "08_starbases_closeup.png", "09_m11_armada.png", "10_m12_fortresses.png",
        "11_m13_rescue.png", "12_m14_beacons.png", "13_m15_sovereign.png",
        "14_m16_last_light.png", "15_m17_passage.png", "16_m18_crown.png",
        "17_m19_garden.png", "18_m20_hollow.png", "19_m21_four_fleets.png",
    ),
    "fleet": tuple(
        f"fleet_{page}_lod{lod}_{view}.png"
        for page in range(1, 5)
        for lod in (0, 1)
        for view in ("overhead", "quarter", "belly", "rear")
    ) + tuple(
        f"pair_{pair}_{view}.png"
        for pair in range(1, 7)
        for view in ("detail", "tactical")
    ),
    "instruments": (
        "01_incoming.png",
        "02_flight_guide.png",
        "03_victory.png",
        "04_defeat.png",
        "05_missions.png", "06_climb.png", "07_dive.png", "08_level.png",
        "09_loop.png", "10_options.png", "11_simulation.png", "12_endless.png", "13_medals.png", "14_record.png",
        "15_school.png", "16_school_wing.png", "17_battle_setup.png", "18_battle.png",
        "19_archive.png", "20_archive_station.png",
    ),
    "effects": (
        "01_cannon.png",
        "02_beam.png",
        "03_ion.png",
        "04_rockets.png",
        "05_salvo.png",
        "06_seekers.png",
        "07_shield.png",
        "08_detonation.png",
        "09_debris.png",
        "10_arrival.png",
        "11_pickups.png",
        "12_afterburner.png",
        "13_twinlaser.png",
    ),
    "projectiles": (
        "01_tactical_dark.png", "02_tactical_bright.png", "03_wide_bright.png",
        "04_impacts.png", "05_impacts_late.png",
        "06_blasts_start.png", "07_blasts_peak.png", "08_blasts_late.png",
        "09_wreck_start.png", "10_wreck_break.png", "11_wreck_late.png",
    ),
    "parts": ("01_whole.png", "02_breaking.png", "03_wounded.png", "04_chase.png", "05_rook.png",
              "06_mines.png", "07_mine_blast.png", "08_storm.png", "09_storm_chase.png",
              "10_broadside.png", "11_slugs.png", "12_shockwave.png",
              "13_ares_circle.png", "14_ares_shot.png",
              "15_rocks.png", "16_rocks_chase.png", "17_rock_break.png", "18_elites.png"),
    "comms": (
        "01_cutscene.png", "02_opening.png", "03_hostile.png", "04_admiral.png",
        "05_wingman.png", "06_voss.png", "07_debrief.png", "07b_victory.png", "07c_victory.png",
        "08_crown.png", "09_homeward.png", "10_fleets.png", "11_jump.png", "12_record.png",
        "13_exile.png", "14_exile_flagship.png", "15_signal.png", "16_signal_meridian.png", "17_doubt.png",
        "18_doubt_end.png", "19_evening.png", "20_evening_wing.png", "21_evening_end.png",
        "22_home.png", "23_home_end.png", "24_older_war.png", "25_older_war_stone.png", "26_gardener.png", "27_choir.png",
    ),
}


def default_editor():
    if os.getenv("UE_EDITOR"):
        return Path(os.environ["UE_EDITOR"]).expanduser()
    ue_root = os.getenv("UE_ROOT")
    if ue_root:
        root = Path(ue_root).expanduser()
        if os.name == "nt":
            return root / "Engine" / "Binaries" / "Win64" / "UnrealEditor.exe"
        if sys.platform == "darwin":
            return root / "Engine" / "Binaries" / "Mac" / "UnrealEditor"
        return root / "Engine" / "Binaries" / "Linux" / "UnrealEditor"
    if sys.platform == "darwin":
        return Path("/Users/Shared/Epic Games/UE_5.9/Engine/Binaries/Mac/UnrealEditor")
    if os.name == "nt":
        program_files = os.environ.get("ProgramFiles", r"C:\Program Files")
        candidates = [
            Path(program_files) / "Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor.exe",
            Path(r"C:\Program Files\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe"),
            Path(r"D:\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe"),
            Path(r"C:\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe"),
        ]
        for candidate in candidates:
            if candidate.is_file():
                return candidate
        return candidates[0]
    return Path(shutil.which("UnrealEditor") or "UnrealEditor")


def resolve_app_executable(app_arg: str) -> Path:
    app_path = Path(app_arg).resolve()
    if app_path.is_file():
        return app_path
    macos_dir = app_path / "Contents" / "MacOS"
    if macos_dir.is_dir():
        exes = [p for p in macos_dir.iterdir() if p.is_file()]
        if exes:
            return exes[0]
    for candidate in (
        app_path / "SpaceFighter.exe",
        app_path / "SpaceFighter" / "Binaries" / "Win64" / "SpaceFighter-Win64-Shipping.exe",
        app_path / "SpaceFighter" / "Binaries" / "Win64" / "SpaceFighter.exe",
    ):
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(f"No playable executable found at or inside {app_path}")


def _paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def measure_png(path: Path):
    raw = path.read_bytes()
    if raw[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"Not a PNG file: {path}")

    pos = 8
    width = height = bit_depth = color_type = interlace = 0
    idat_parts = []
    while pos + 8 <= len(raw):
        length = struct.unpack(">I", raw[pos:pos + 4])[0]
        chunk_type = raw[pos + 4:pos + 8]
        data = raw[pos + 8:pos + 8 + length]
        pos += 12 + length
        if chunk_type == b"IHDR":
            width, height, bit_depth, color_type, _comp, _filt, interlace = struct.unpack(">IIBBBBB", data)
        elif chunk_type == b"IDAT":
            idat_parts.append(data)
        elif chunk_type == b"IEND":
            break

    if bit_depth != 8 or color_type not in (2, 6) or interlace != 0:
        raise ValueError(
            f"Unsupported PNG format in {path.name}: bit_depth={bit_depth}, color_type={color_type}, interlace={interlace}"
        )

    bpp = 3 if color_type == 2 else 4
    stride = width * bpp
    decompressed = zlib.decompress(b"".join(idat_parts))

    step_x = max(1, width // 64)
    step_y = max(1, height // 36)
    sample_xs = range(0, width, step_x)
    prev = bytearray(stride)
    cur = bytearray(stride)

    sum_lum = 0.0
    max_lum = 0.0
    count = 0.0
    offset = 0

    for y in range(height):
        filt = decompressed[offset]
        offset += 1
        row_end = offset + stride
        scan = decompressed[offset:row_end]
        offset = row_end

        if filt == 0:
            cur[:] = scan
        elif filt == 1:
            for i in range(stride):
                left = cur[i - bpp] if i >= bpp else 0
                cur[i] = (scan[i] + left) & 0xFF
        elif filt == 2:
            for i in range(stride):
                cur[i] = (scan[i] + prev[i]) & 0xFF
        elif filt == 3:
            for i in range(stride):
                left = cur[i - bpp] if i >= bpp else 0
                up = prev[i]
                cur[i] = (scan[i] + ((left + up) >> 1)) & 0xFF
        elif filt == 4:
            for i in range(stride):
                left = cur[i - bpp] if i >= bpp else 0
                up = prev[i]
                up_left = prev[i - bpp] if i >= bpp else 0
                cur[i] = (scan[i] + _paeth(left, up, up_left)) & 0xFF
        else:
            raise ValueError(f"Unknown PNG filter type {filt} on row {y}")

        if y % step_y == 0:
            for x in sample_xs:
                idx = x * bpp
                r = cur[idx] / 255.0
                g = cur[idx + 1] / 255.0
                b = cur[idx + 2] / 255.0
                lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
                sum_lum += lum
                if lum > max_lum:
                    max_lum = lum
                count += 1.0

        prev, cur = cur, prev

    mean_lum = sum_lum / count if count > 0.0 else 0.0
    return f"{width}x{height}", mean_lum, max_lum


def measure_mix(path):
    with wave.open(str(path), "rb") as stream:
        if stream.getsampwidth() != 2 or stream.getnchannels() < 2:
            raise ValueError(f"Expected 16-bit stereo mixer capture at {path}")
        duration = stream.getnframes() / stream.getframerate()
        data = array("h", stream.readframes(stream.getnframes()))
    peak = max(map(abs, data), default=0) / 32768
    rms = math.sqrt(sum(x * x for x in data) / max(1, len(data))) / 32768
    clipped = sum(1 for x in data if abs(x) >= 32767)
    print(f"  Game mix {duration:.2f}s  peak {20*math.log10(max(peak, 1e-8)):.1f} dBFS  "
          f"RMS {20*math.log10(max(rms, 1e-8)):.1f} dBFS  clipped samples {clipped}")
    return duration > 1 and rms > .001 and clipped == 0


def main():
    parser = argparse.ArgumentParser(description="Capture self-review screenshots & telemetry from UE 5.9.")
    parser.add_argument("--tag", default="latest", help="Subdirectory under build/review/")
    parser.add_argument("--suite", choices=tuple(SUITES), default="core", help="Screenshot suite to capture")
    parser.add_argument("--app", help="Optional packaged macOS .app or Windows executable/folder path")
    parser.add_argument("--res", default="1600x900", help="Viewport resolution WxH (default: 1600x900)")
    parser.add_argument("--timeout", type=int, default=180, help="Timeout in seconds")
    parser.add_argument("--audio", action="store_true", help="Capture and check the offline game mix")
    args = parser.parse_args()

    expected_shots = SUITES[args.suite]
    res_x, res_y = args.res.lower().split("x")
    base = (ROOT / "build" / "review").resolve()
    out_dir = (base / args.tag).resolve()
    if out_dir.parent != base:
        parser.error("--tag must name one folder within build/review")
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    log_path = out_dir / "unreal.log"

    if args.app:
        exe = resolve_app_executable(args.app)
        cmd = [
            str(exe),
            "-SelfReview",
            f"-SelfReviewSuite={args.suite}",
            f"-SelfReviewOut={out_dir}",
            f"-ResX={res_x}",
            f"-ResY={res_y}",
            "-Windowed",
            "-NoSound",
            f"-abslog={log_path}",
        ]
    else:
        editor = default_editor()
        if not editor.is_file():
            parser.error("Set UE_EDITOR or UE_ROOT to your UE 5.9 installation (could not find UnrealEditor).")
        cmd = [
            str(editor),
            str(UPROJECT),
            "/Game/Maps/MissionOne",
            "-game",
            "-SelfReview",
            f"-SelfReviewSuite={args.suite}",
            f"-SelfReviewOut={out_dir}",
            f"-ResX={res_x}",
            f"-ResY={res_y}",
            "-Windowed",
            "-NoSound",
            f"-abslog={log_path}",
        ]

    if args.audio:
        cmd.remove("-NoSound")
        cmd.extend(["-CaptureMix", "-DeterministicAudio"])
    if args.audio or args.suite in {"effects", "instruments", "projectiles", "comms", "parts"}:
        # UE 5.9's offline device advances 1/30 s per tick on initialization.
        cmd.extend(["-UseFixedTimeStep", "-FPS=30"])
    print(f"Running self-review ({args.tag}): {' '.join(cmd)}")
    proc = subprocess.run(cmd, timeout=args.timeout)
    if proc.returncode != 0:
        print(f"WARN: UE exited with rc={proc.returncode}; checking outputs in {out_dir}")

    failed = False

    # On macOS, UnrealEditor may relaunch detached and return early; poll up to timeout for all outputs.
    deadline = time.time() + float(args.timeout)
    while time.time() < deadline:
        if all((out_dir / name).exists() for name in expected_shots) and (out_dir / "telemetry.json").exists():
            # Give the last PNG/JSON write a brief beat to flush cleanly.
            time.sleep(1.0)
            break
        if log_path.is_file():
            tail = log_path.read_text(encoding="utf-8", errors="ignore")[-16384:]
            if any(marker in tail for marker in ("Critical error:", "Fatal error:", "StaticShutdownAfterError")):
                sys.exit(f"Unreal crashed during the capture. See {log_path}")
        time.sleep(0.5)

    missing = [name for name in expected_shots if not (out_dir / name).exists()]
    if missing:
        print(f"FAIL: Missing screenshots: {missing}", file=sys.stderr)
        sys.exit(1)

    telemetry_path = out_dir / "telemetry.json"
    if not telemetry_path.exists():
        print(f"FAIL: Missing {telemetry_path}", file=sys.stderr)
        sys.exit(1)

    log_text = log_path.read_text(encoding="utf-8", errors="ignore") if log_path.exists() else ""
    mat_compile_errors = log_text.count("Failed to compile Material")
    nanite_warnings = log_text.count("missing usage flag Nanite")
    print(f"\n--- Log Hygiene ---")
    print(f"  Material Compile Errors: {mat_compile_errors}  [{'PASS' if mat_compile_errors == 0 else 'FAIL'}]")
    print(f"  Nanite Usage Warnings:   {nanite_warnings}  [{'PASS' if nanite_warnings == 0 else 'WARN'}]")
    if mat_compile_errors > 0 or any(marker in log_text for marker in (
        "Critical error:", "Fatal error:", "Missing instrument font", "Missing effect material",
        "Ensure condition failed:", "StaticShutdownAfterError", "Missing fleet finish", "Missing fleet LOD",
    )):
        failed = True

    print(f"\n=== Self-Review Report: {args.tag} ({args.suite}, {out_dir}) ===")
    for name in expected_shots:
        p = out_dir / name
        size_kb = p.stat().st_size / 1024.0
        dims, mean_lum, max_lum = measure_png(p)
        status = "PASS" if (size_kb > 10 and max_lum > 0.05) else "WARN(dark/tiny)"
        if max_lum <= 0.01:
            status = "FAIL(black)"
            failed = True
        print(f"  {name:28s} {dims:>9s}  {size_kb:7.1f} KB  lum={mean_lum:.3f} max={max_lum:.3f}  [{status}]")

    data = json.loads(telemetry_path.read_text(encoding="utf-8"))
    mats = data.get("materials_loaded", {})
    missing_mats = [k for k, v in mats.items() if not v]
    if not mats or missing_mats or "Missing orbital" in log_text or "Missing combat audio" in log_text:
        failed = True
    if args.suite == "effects":
        laser = next((shot for shot in data.get("shots", []) if shot["file"] == "13_twinlaser.png"), None)
        if not laser or laser["projectiles"] != 2:
            print("FAIL: expected one projectile from each Twinboom arm", file=sys.stderr)
            failed = True
    if args.suite == "campaign":
        for line in log_text.splitlines():
            if "Armada review M" in line:
                print("  " + line.split("Display: ")[-1])
        for mission in (11, 12):
            if not any(shot["mission"] == mission and shot["alive_allies"] >= 40 and shot["alive_hostiles"] > 0
                       for shot in data["shots"]):
                print(f"FAIL: missing veteran fleet battle in M{mission}", file=sys.stderr)
                failed = True
    if args.suite == "instruments":
        heights = {shot["file"]: shot.get("altitude_cm", 0) for shot in data.get("shots", [])}
        settled = heights.get("08_level.png", 9999)
        expected = 0.0 if data["auto_return_to_plane"] else heights.get("07_dive.png", 0)
        if (heights.get("06_climb.png", 0) < 4300 or heights.get("07_dive.png", 0) > -4300
                or abs(settled - expected) > 0.1):
            print("FAIL: incorrect climb, dive or release behavior in altitude captures", file=sys.stderr)
            failed = True
    if data.get("altitude_excess_cm", 0) >= 1.0:
        failed = True
    if args.audio and not measure_mix(out_dir / "combat.wav"):
        failed = True
    print("\n--- Telemetry ---")
    print(f"  Viewport: {data.get('viewport_w')}x{data.get('viewport_h')}  Avg: {data.get('avg_fps')} FPS ({data.get('avg_frame_ms')} ms)")
    print(f"  Excess altitude: {data.get('altitude_excess_cm')} cm  [{'PASS' if data.get('altitude_excess_cm', 99) < 1.0 else 'WARN'}]")
    print(f"  Materials Loaded: {len(mats) - len(missing_mats)}/{len(mats)}  missing={missing_mats}")
    print(f"  Cutscene Phase/Control Bug Detected: {data.get('cutscene_phase_bug_check')}")
    for shot in data.get("shots", []):
        print(
            f"    {shot['file']:28s} cam={shot['camera']:16s} m={shot['mission']} "
            f"allies={shot['alive_allies']} hostiles={shot['alive_hostiles']} "
            f"proj={shot['projectiles']} player_px={shot['player_px_size']}"
        )

    if failed:
        sys.exit(2)


if __name__ == "__main__":
    main()
