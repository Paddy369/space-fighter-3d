"""Run the Unreal editor unattended and save the complete fleet import log."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys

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
    parser.add_argument("--published", action="store_true", help="Use Blender's published GLBs.")
    parser.add_argument("--source", type=Path, help="Override directory containing <ship>/ship.json packages.")
    args = parser.parse_args()
    editor = editor_path()
    if not editor.is_file():
        parser.error("Set UE_EDITOR to the path to your UnrealEditor-Cmd executable.")
    if args.source:
        source = args.source.resolve()
    else:
        source = ROOT / "build" / ("published" if args.published else "ships")
    if not any(source.glob("*/ship.json")):
        parser.error(f"No ships under {source}. Build them first.")
    script = ROOT / "unreal/import_fleet.py"
    log = ROOT / "build/ue-import.log"
    # Pass the input choice separately so project paths with spaces stay intact.
    env = dict(os.environ, SF_IMPORT_PUBLISHED="1" if args.published else "0")
    if args.source:
        env["SF_IMPORT_SOURCE"] = str(source)
    else:
        env.pop("SF_IMPORT_SOURCE", None)
    # The Python commandlet starts before StaticMeshEditorSubsystem is available.
    command = [str(editor), str(PROJECT), f"-ExecutePythonScript={script}",
               "-unattended", "-nop4", "-nullrhi", "-nosplash", "-nosound",
               "-stdout", "-FullStdOutLogOutput", "-NoCrashDialog"]
    print(f"Starting Unreal import from {source}. First startup can take a few minutes.", flush=True)
    print(f"Logging to {log}", flush=True)
    complete = False
    with log.open("w", encoding="utf-8") as output:
        with subprocess.Popen(command, cwd=PROJECT.parent, env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True, errors="replace") as process:
            for line in process.stdout:
                output.write(line)
                if "Fleet import" in line or "LogPython: Error" in line or "Fatal error" in line:
                    print(line.rstrip(), flush=True)
                    output.flush()
                if "Fleet import complete" in line:
                    complete = True
    if process.returncode or not complete:
        raise SystemExit(f"Unreal import did not finish. Check {log}")


if __name__ == "__main__":
    main()
