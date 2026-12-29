"""Run an Unreal Editor Python script unattended against the SpaceFighter project."""

import argparse
import os
from pathlib import Path
import queue
import shutil
import subprocess
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "unreal/SpaceFighter/SpaceFighter.uproject"


def editor_path():
    if os.getenv("UE_EDITOR"):
        return Path(os.environ["UE_EDITOR"]).expanduser()
    ue_root = os.getenv("UE_ROOT")
    if ue_root:
        root = Path(ue_root).expanduser()
        if os.name == "nt":
            return root / "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
        if sys.platform == "darwin":
            return root / "Engine/Binaries/Mac/UnrealEditor-Cmd"
        return root / "Engine/Binaries/Linux/UnrealEditor-Cmd"
    if sys.platform == "darwin":
        return Path("/Users/Shared/Epic Games/UE_5.9/Engine/Binaries/Mac/UnrealEditor-Cmd")
    if os.name == "nt":
        program_files = os.environ.get("ProgramFiles", r"C:\Program Files")
        candidates = [
            Path(program_files) / "Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe",
            Path(r"C:\Program Files\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"),
            Path(r"D:\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"),
            Path(r"C:\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"),
        ]
        for candidate in candidates:
            if candidate.is_file():
                return candidate
        return candidates[0]
    return Path(shutil.which("UnrealEditor-Cmd") or shutil.which("UnrealEditor") or "UnrealEditor-Cmd")


def _reader_thread(stream, out_queue):
    try:
        for line in stream:
            out_queue.put(line)
    finally:
        out_queue.put(None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("script", type=Path, help="Path to Python script to run in Unreal.")
    parser.add_argument("--env", action="append", default=[], metavar="KEY=VALUE",
                        help="Extra environment variable to pass to the editor.")
    parser.add_argument("--log", type=Path, default=ROOT / "build/ue-script.log")
    parser.add_argument("--expect", action="append", default=[],
                        help="Substring that must appear in the editor output log.")
    parser.add_argument("--shutdown-grace", type=float, default=15.0,
                        help="Seconds to wait for UE 5.9 exit after Python shutdown begins.")
    parser.add_argument("--rhi", action="store_true",
                        help="Run with the renderer enabled (needed for material shader compilation).")
    args = parser.parse_args()

    editor = editor_path()
    if not editor.is_file():
        parser.error("Set UE_EDITOR or UE_ROOT to your UE 5.9 installation (could not find UnrealEditor-Cmd).")
    script = args.script.resolve()
    if not script.is_file():
        parser.error(f"Script not found: {script}")

    env = dict(os.environ)
    for item in args.env:
        if "=" not in item:
            parser.error(f"Invalid --env entry: {item}")
        key, value = item.split("=", 1)
        env[key] = value

    log = args.log.resolve()
    log.parent.mkdir(parents=True, exist_ok=True)
    command = [str(editor), str(PROJECT), f"-ExecutePythonScript={script}",
               "-unattended", "-nop4", "-nosplash", "-nosound",
               "-stdout", "-FullStdOutLogOutput", "-NoCrashDialog"]
    if not args.rhi:
        command.insert(5, "-nullrhi")
    print(f"Running {script.name} in UE 5.9 (log: {log})", flush=True)
    found = {marker: False for marker in args.expect}
    forced_exit = False
    shutdown_at = None
    eof_seen = False

    def handle_line(line, output):
        nonlocal shutdown_at
        output.write(line)
        if any(tag in line for tag in ("LogPython:", "Fatal error", "Fleet ", "Saved ", "Round-trip", "FlightRange")):
            if "start-up script" not in line and "Content Module" not in line and "Registered test runner" not in line:
                print(line.rstrip(), flush=True)
                output.flush()
        for marker in found:
            if marker in line:
                found[marker] = True
        if "interpreter shutdown" in line and shutdown_at is None:
            shutdown_at = time.monotonic()

    with log.open("w", encoding="utf-8") as output:
        with subprocess.Popen(command, cwd=PROJECT.parent, env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True, errors="replace") as process:
            line_queue = queue.Queue()
            thread = threading.Thread(target=_reader_thread, args=(process.stdout, line_queue), daemon=True)
            thread.start()
            while True:
                try:
                    line = line_queue.get(timeout=1.0)
                except queue.Empty:
                    if process.poll() is not None and eof_seen:
                        break
                    if shutdown_at is not None and found and all(found.values()):
                        if time.monotonic() - shutdown_at > args.shutdown_grace:
                            print("All expected markers logged; terminating hung UE 5.9 shutdown.", flush=True)
                            process.terminate()
                            try:
                                process.wait(timeout=5)
                            except subprocess.TimeoutExpired:
                                process.kill()
                                process.wait(timeout=5)
                            forced_exit = True
                            break
                    continue
                if line is None:
                    eof_seen = True
                    if process.poll() is not None:
                        break
                    continue
                handle_line(line, output)
            # Drain any trailing buffered lines.
            while True:
                try:
                    item = line_queue.get_nowait()
                except queue.Empty:
                    break
                if item is not None:
                    handle_line(item, output)
            thread.join(timeout=2.0)

    missing = [m for m, ok in found.items() if not ok]
    if (process.returncode and not forced_exit) or missing:
        raise SystemExit(f"Unreal script failed (rc={process.returncode}, missing={missing}). Check {log}")


if __name__ == "__main__":
    main()
