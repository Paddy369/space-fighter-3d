"""Run an Unreal Editor Python script unattended against the SpaceFighter project."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "unreal/SpaceFighter/SpaceFighter.uproject"


def editor_path():
    if os.getenv("UE_EDITOR"):
        return Path(os.environ["UE_EDITOR"]).expanduser()
    if sys.platform == "darwin":
        return Path("/Users/Shared/Epic Games/UE_5.9/Engine/Binaries/Mac/UnrealEditor-Cmd")
    if os.name == "nt":
        return Path(os.environ["ProgramFiles"]) / "Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
    return Path(shutil.which("UnrealEditor-Cmd") or shutil.which("UnrealEditor") or "UnrealEditor-Cmd")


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
    args = parser.parse_args()

    editor = editor_path()
    if not editor.is_file():
        parser.error("Set UE_EDITOR to the path to your UnrealEditor-Cmd executable.")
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
               "-unattended", "-nop4", "-nullrhi", "-nosplash", "-nosound",
               "-stdout", "-FullStdOutLogOutput", "-NoCrashDialog"]
    print(f"Running {script.name} in UE 5.9 (log: {log})", flush=True)
    found = {marker: False for marker in args.expect}
    forced_exit = False
    shutdown_at = None
    with log.open("w", encoding="utf-8") as output:
        with subprocess.Popen(command, cwd=PROJECT.parent, env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True, errors="replace") as process:
            import select
            while True:
                if process.poll() is not None:
                    break
                ready, _, _ = select.select([process.stdout], [], [], 1.0)
                if ready:
                    line = process.stdout.readline()
                    if not line:
                        continue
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
                elif shutdown_at is not None and found and all(found.values()):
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
            # Drain any trailing buffered stdout.
            for line in process.stdout:
                output.write(line)
                for marker in found:
                    if marker in line:
                        found[marker] = True
    missing = [m for m, ok in found.items() if not ok]
    if (process.returncode and not forced_exit) or missing:
        raise SystemExit(f"Unreal script failed (rc={process.returncode}, missing={missing}). Check {log}")


if __name__ == "__main__":
    main()
