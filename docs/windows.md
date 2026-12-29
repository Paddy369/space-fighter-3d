# Building & Testing on Windows 11

All 27 vessels, all 10 campaign missions, 11 authored materials, 8 planet/moon
textures, 15 procedural SFX WAVs, both maps (`MissionOne` & `FlightRange`), and
the Windows app icon (`unreal/SpaceFighter/Build/Windows/Application.ico`) are
ready to clone and build natively on Windows 11.

**Blender is not required on Windows.** `python -m fleet` generates all 27
GLB ship packages using only the Python standard library, and all Unreal
materials, textures, audio, and maps are already tracked in Git.

## 1. Before Cloning (on macOS)

Commit and push your working branch so the remote repository contains:
- All 27 vessel definitions (`fleet/`) and Blender masters (`art/ships/`)
- Complete UE 5.9 C++ module (Missions 1–10 + M10 Grand Finale)
- Tracked Unreal assets (`Content/Maps/`, `Content/Materials/`, `Content/Textures/`, `Content/Audio/`)
- Both app icons (`Build/Mac/Application.icns` and `Build/Windows/Application.ico`)
- Cross-platform scripts (`tools/run_unreal.py`, `tools/self_review.py`, `tools/build_windows.ps1`)

## 2. Prerequisites on Windows 11

1. **Git for Windows** — https://git-scm.com/download/win
2. **Python 3.11+** — https://www.python.org/downloads/ *(check "Add python.exe to PATH")*
3. **Unreal Engine 5.9** — installed via Epic Games Launcher
4. **Visual Studio 2022 Community** with these workloads/components checked:
   - *Desktop development with C++*
   - *Game development with C++*
   - *Windows 11 SDK* (latest)

## 3. Quick Start After `git clone`

Open **PowerShell** inside the cloned repository root:

```powershell
# Clone the repo
git clone <YOUR_REPO_URL>
cd space-fighter-3d

# Option A: Build ships + compile Editor + import + verify + open Unreal Editor
powershell -ExecutionPolicy Bypass -File .\tools\build_windows.ps1 -OpenEditor

# Option B: Build standalone SpaceFighter.exe (Win64 Shipping) + run both self-review suites
powershell -ExecutionPolicy Bypass -File .\tools\build_windows.ps1 -Package -SelfReview

# If UE 5.9 is installed in a custom location (e.g. D: drive):
powershell -ExecutionPolicy Bypass -File .\tools\build_windows.ps1 -UeRoot "D:\Epic Games\UE_5.9" -Package -SelfReview
```

The standalone Windows executable will be written to:
```text
build\win64-package\Windows\SpaceFighter.exe
```

When you only changed C++ code later and already imported the 27 ships once,
add `-SkipImport` to skip regenerating and re-importing ships:
```powershell
powershell -ExecutionPolicy Bypass -File .\tools\build_windows.ps1 -SkipImport -Package
```

## 4. Manual Step-by-Step Commands

If you prefer running each step individually:

```powershell
$env:UE_ROOT = "C:\Program Files\Epic Games\UE_5.9"
$env:UE_EDITOR = "$env:UE_ROOT\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"

# 1. Build all 27 portable GLB ship packages (stdlib-only)
python -m fleet

# 2. Run unit tests (expect 8/8 OK)
python -m unittest discover -s tests -v

# 3. Compile SpaceFighterEditor (Win64 Development)
& "$env:UE_ROOT\Engine\Build\BatchFiles\Build.bat" SpaceFighterEditor Win64 Development `
    "-Project=$PWD\unreal\SpaceFighter\SpaceFighter.uproject" -WaitMutex -FromMsBuild

# 4. Import all 27 ships into /Game/Generated/Ships and disable Nanite
python tools\run_unreal.py unreal\import_fleet.py --expect "Fleet import complete for 27 ships"
python tools\run_unreal.py unreal\fix_ship_materials.py --expect "Disabled Nanite on 27 ship meshes"

# 5. Verify MissionOne map, 11 materials, and 27-vessel catalog
python tools\run_unreal.py unreal\verify_mission_one.py --rhi `
    --expect "MissionOne map, 11 materials and 27-vessel catalog verified"

# 6. Cook & package standalone Win64 Shipping executable
& "$env:UE_ROOT\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun `
    "-project=$PWD\unreal\SpaceFighter\SpaceFighter.uproject" -noP4 `
    -platform=Win64 -clientconfig=Shipping -serverconfig=Shipping `
    -cook -allmaps -build -stage -pak -archive `
    "-archivedirectory=$PWD\build\win64-package" -utf8output

# 7. Run automated self-review against the packaged .exe (pure Python PNG check)
python tools\self_review.py --suite core --tag win64_core --app "build\win64-package\Windows\SpaceFighter.exe"
python tools\self_review.py --suite campaign --tag win64_campaign --app "build\win64-package\Windows\SpaceFighter.exe"
```

## 5. Troubleshooting

- **PowerShell blocks scripts:** Always invoke with `-ExecutionPolicy Bypass` as shown above, or run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
- **UE 5.9 not found:** Set `$env:UE_ROOT` or pass `-UeRoot "D:\Your\UE_5.9\Path"`. Both `tools\run_unreal.py` and `tools\self_review.py` automatically respect `UE_ROOT` and `UE_EDITOR`.
- **Slow first shader compile / cook:** The very first launch or cook compiles D3D12 SM6 shaders and fills `DerivedDataCache`. Subsequent builds are much faster.
- **Antivirus / Windows Defender slowdown:** Adding exclusions for `unreal\SpaceFighter\Intermediate` and `build\` noticeably speeds up C++ compiling and cooking.
- **First run on Windows fails to open `SpaceFighter.exe`:** Make sure Visual C++ Redistributables (2015–2022 x64) are installed — Visual Studio 2022 installs them automatically.
- **Missing ships inside `Content/Generated/`:** This folder is intentionally gitignored; step 4 (`import_fleet.py`) recreates it cleanly from `build\ships\`.

## Opening campaign regression check

Build the Development editor target after C++ changes. From PowerShell in the
repository root, set `UE_ROOT` to your installed engine directory. For example,

```powershell
$env:UE_ROOT = 'F:\Program Files\Epic Games\UE_5.9'
& "$env:UE_ROOT\Engine\Build\BatchFiles\Build.bat" SpaceFighterEditor Win64 Development "-Project=$PWD\unreal\SpaceFighter\SpaceFighter.uproject" -WaitMutex
powershell -NoProfile -ExecutionPolicy Bypass -File tools/check_flight.ps1 -Fps 30
powershell -NoProfile -ExecutionPolicy Bypass -File tools/check_flight.ps1 -Fps 60
```

The check runs the MissionOne map headlessly. It watches each intro, checks
the handoff, flies an automated pilot using the ship's weapons and cooldowns,
and requires enemy fire, a successful escort and victory in all three missions.
After each win it restarts, skips the briefing and destroys the allied fleet
to verify defeat. Finally two coincident bolts must cross an ally and both hit
the target. The check also validates the first wave's distance, arrival
collision state, pulse speed, seeker steering and rocket acceleration.
It saves and reloads fleet rosters under temporary slot names and removes
those slots on success. Player slots are named `FleetForMission2` through
`FleetForMission4` in the game's Saved/SaveGames folder. Logs are written to `build/flight-<fps>.log`.

For a visual check, run `python tools/self_review.py --suite core --tag opening`.
The screenshots use staged positions. Play with a mouse to judge difficulty
and input feel. In tactical view the guns converge at the cursor while the
hull turns. The gold lead ring predicts a moving target's position for the
primary guns. Press T to cycle the tracked ship, C for chase view, and
use the wheel to zoom. Bracket keys cycle hulls in FlightRange.

Add `-Capture` to the flight check to render the opening sequences and
combat offscreen. The images go to `build/review/flight-<fps>/`.
