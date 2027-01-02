# Building & Testing on Windows 11

All 59 vessels, all 21 campaign missions, 24 authored materials (plus 33 hull
finish instances), 6 Webb sky fields, 7 textured worlds, 99 PCM sounds including four music stems,
both maps (`MissionOne` & `FlightRange`), and the Windows app icon
(`unreal/SpaceFighter/Build/Windows/Application.ico`) are ready to build
natively on Windows 11.

**Blender is not required on Windows.** Sync the finished ships into
`build\published\` and always pass `-Published`. Without it the script falls back to
`python -m fleet`, which builds simple stand-ins instead of the real ships. All Unreal
materials, textures, audio, and maps are already tracked in Git.

## 1. Before Cloning (on macOS)

Commit and push your working branch so the remote repository contains:
- All vessel definitions (`fleet/`) and Blender masters (`art/ships/`)
- Complete UE 5.9 C++ module (Missions 1–21 including the M11–M12 fleet battles and the scripted M13–M21)
- Tracked Unreal assets (`Content/Maps/`, `Content/Materials/`, `Content/Textures/`, `Content/Audio/`)
- Both app icons (`Build/Mac/Application.icns` and `Build/Windows/Application.ico`)
- Cross-platform scripts (`tools/run_unreal.py`, `tools/self_review.py`, `tools/build_windows.ps1`)

## 2. Prerequisites on Windows 11

1. **Git for Windows** — https://git-scm.com/download/win (includes Git LFS). The build does not need the
   Blender masters, so set `$env:GIT_LFS_SKIP_SMUDGE = 1` before cloning to save about 2 GB of LFS traffic.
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

# Option A: Compile Editor + import published ships + verify + open Unreal Editor
powershell -ExecutionPolicy Bypass -File .\tools\build_windows.ps1 -Published -OpenEditor

# Option B: Build standalone SpaceFighter.exe (Win64 Shipping) using published 4K PBR ships
powershell -ExecutionPolicy Bypass -File .\tools\build_windows.ps1 -Published -Package

# Option C: Build standalone SpaceFighter.exe (Win64 Shipping) + run both self-review suites
powershell -ExecutionPolicy Bypass -File .\tools\build_windows.ps1 -Published -Package -SelfReview

# If UE 5.9 is installed in a custom location (e.g. F: drive):
powershell -ExecutionPolicy Bypass -File .\tools\build_windows.ps1 -UeRoot "F:\Program Files\Epic Games\UE_5.9" -Published -Package
```

The standalone Windows executable will be written to:
```text
build\win64-package\SpaceFighter.exe
build\win64-package\SpaceFighterConfig.ini
build\win64-package\SpaceFighter\Binaries\Win64\SpaceFighter-Win64-Shipping.exe
```

Edit `SpaceFighterConfig.ini` next to `SpaceFighter.exe` (or in
`SpaceFighter\Saved\Config\SpaceFighterConfig.ini`) and restart a mission to
tune flight speed, elevation, difficulty levels, weapon balance, thruster visuals, late-mission
spawn spacing, or any ship's `[Ship.<key>]` stats/scale without rebuilding.

When you only changed C++ code later and already imported the ships once,
add `-SkipImport` to skip regenerating and re-importing ships:
```powershell
powershell -ExecutionPolicy Bypass -File .\tools\build_windows.ps1 -SkipImport -Package
```

## 3b. Remote Mac ↔ Windows Sync & Shipping `.exe` Pipeline

When authoring/refining ships in Blender on macOS and building the Win64
Shipping `.exe` on a LAN Windows host (default SSH shell: PowerShell, legacy
SCP flag `-O` required when OpenSSH SFTP subsystem is disabled):

```sh
WIN_HOST="paddy@192.168.2.103"
WIN_REPO="E:/Projects/space-fighter-3d"
WIN_UE="F:\Program Files\Epic Games\UE_5.9"
WIN_HTTPS="https://github.com/Paddy369/space-fighter-3d.git"
```

### Step 1 — Publish changed ships on macOS

Publish and check each changed ship as described in the [ship pipeline](ship-pipeline.md).
One takes about a minute and a half, and two can run at once.

### Step 2 — Fast Git sync & incremental `build/published/` transfer

All code and tracked Unreal assets (`Content/Maps/`, `Content/Materials/`,
`Content/Textures/`, `Content/Audio/`, `Content/Fonts/`) sync through GitHub.
Only large gitignored ship packages in `build/published/` (about 125 MB per
ship) need manual transfer over LAN via `tar` + `scp -O`; `Content/Generated/`
(~1.4 GB) is rebuilt automatically on Windows by `import_fleet.py`.

> **Important (non-interactive SSH on Windows):** Always pass `-n` to `ssh` and
> pull over HTTPS (`$WIN_HTTPS`) instead of running `git pull origin main` over
> an SSH remote. Git on Windows uses `C:\Windows\System32\OpenSSH\ssh.exe`,
> which authenticates to GitHub and then deadlocks on stdio pipes inside
> non-interactive Windows `sshd` sessions (even though `git pull` works
> normally in an interactive desktop PowerShell window). Pulling via HTTPS and
> advancing `refs/remotes/origin/main` completes in a few seconds without
> changing the SSH `origin` URL.

```sh
# 1. Push commits from macOS, preflight Windows (no running editor/game), and fast-forward via HTTPS
git push origin main
ssh -n "$WIN_HOST" "Set-Location E:\Projects\space-fighter-3d; \
  Get-Process UnrealEditor*, SpaceFighter* -ErrorAction SilentlyContinue; \
  git pull --ff-only $WIN_HTTPS main; \
  git update-ref refs/remotes/origin/main HEAD; \
  git log -n 2 --oneline; \
  Get-ChildItem build\published -Directory | Select-Object Name, LastWriteTime"

# 2. If any ship in build/published/ was added or modified, tar and sync ONLY
#    the changed folder(s) (list space-separated names, or '.' on a fresh Windows host)
tar -cf /tmp/sf_published.tar -C build/published twinboom
scp -O /tmp/sf_published.tar "$WIN_HOST:$WIN_REPO/build/"
ssh -n "$WIN_HOST" "Set-Location E:\Projects\space-fighter-3d; \
  New-Item -ItemType Directory -Force build\published | Out-Null; \
  tar -xf build\sf_published.tar -C build\published; \
  Remove-Item build\sf_published.tar -Force; \
  (Get-ChildItem build\published -Filter ship.json -Recurse).Count"
rm -f /tmp/sf_published.tar
```

If someone is working in the Windows checkout, leave it alone. Clone `$WIN_HTTPS` into a folder of its own,
sync `build/published/` there and build from that folder.

### Step 3 — Compile, import, verify & package `SpaceFighter.exe` on Windows

Ensure no `UnrealEditor` or `SpaceFighter` process is open on Windows, then
choose the fastest build mode over SSH:

```sh
# Fast path (C++, maps, materials, or audio changed — no build/published/ ship changes):
# Skips re-importing the ship GLBs, Nanite pass, and capital detail pass.
ssh -n -o ServerAliveInterval=30 "$WIN_HOST" \
  "Set-Location E:\Projects\space-fighter-3d; \
   powershell -ExecutionPolicy Bypass -File .\tools\build_windows.ps1 \
   -UeRoot '$WIN_UE' -SkipImport -Package"

# If the packaged game is open, add -PackageDir 'build\win64-next' to build beside it.

# Full ship-import path (use whenever any ship in build/published/ was added/updated, or on a fresh host):
ssh -n -o ServerAliveInterval=30 "$WIN_HOST" \
  "Set-Location E:\Projects\space-fighter-3d; \
   powershell -ExecutionPolicy Bypass -File .\tools\build_windows.ps1 \
   -UeRoot '$WIN_UE' -Published -Package"
```

What `-Published -Package` runs automatically on the Windows host:
1. Compiles `SpaceFighterEditor` (Win64 Development) via Visual Studio 2022.
2. Clears cached `Textures`, `Materials`, and `SourceLOD` folders under
   `Content\Generated\Ships\{Katuri_*,Terran_*,Syrrith_*,Ozuun_*,Aurean_*}` and runs `import_fleet.py`
   (`SF_IMPORT_PUBLISHED=1`, `SF_CLEAN_IMPORT=1`) for all vessels.
3. Disables Nanite on all ship meshes (`fix_ship_materials.py`).
4. Applies `M_CapitalHull_Master` detail instances to all painted ships
   (`SF_CAPITAL_SHIP=painted`).
5. Verifies `MissionOne`, 24 parent materials, 99 PCM sounds, and all vessels
   (`verify_mission_one.py`).
6. Runs `RunUAT.bat BuildCookRun` (Win64 Shipping) archiving into
   `E:\Projects\space-fighter-3d\build\win64-package\SpaceFighter.exe`.

Verify the archived executable and cooked `.ucas`/`.pak` files (with full
untruncated timestamps and byte counts):

```sh
ssh -n "$WIN_HOST" "Get-ChildItem E:\Projects\space-fighter-3d\build\win64-package\SpaceFighter.exe, \
  E:\Projects\space-fighter-3d\build\win64-package\SpaceFighter\Binaries\Win64\SpaceFighter-Win64-Shipping.exe, \
  E:\Projects\space-fighter-3d\build\win64-package\SpaceFighter\Content\Paks\* | \
  ForEach-Object { '{0} | {1:yyyy-MM-dd HH:mm:ss} | {2:N0} bytes' -f \$_.Name, \$_.LastWriteTime, \$_.Length }"
```

## 4. Manual Step-by-Step Commands

If you prefer running each step individually:

```powershell
$env:UE_ROOT = "C:\Program Files\Epic Games\UE_5.9"
$env:UE_EDITOR = "$env:UE_ROOT\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"

# 1. Sync build\published from macOS first (section 3b)
$env:SF_IMPORT_PUBLISHED = "1"
$env:SF_CLEAN_IMPORT = "1"

# 2. Run unit tests (WAV checks require local audio masters)
python -m unittest discover -s tests -v

# 3. Compile SpaceFighterEditor (Win64 Development)
& "$env:UE_ROOT\Engine\Build\BatchFiles\Build.bat" SpaceFighterEditor Win64 Development `
    "-Project=$PWD\unreal\SpaceFighter\SpaceFighter.uproject" -WaitMutex -FromMsBuild

# 4. Import all ships into /Game/Generated/Ships and disable Nanite
python tools\run_unreal.py unreal\import_fleet.py --expect "Fleet import complete"
python tools\run_unreal.py unreal\fix_ship_materials.py --expect "Disabled Nanite on"
python tools\run_unreal.py unreal\apply_capital_detail.py --env SF_CAPITAL_SHIP=painted --expect "Applied shared hull shader to"

# 5. Verify MissionOne map, 24 materials, and vessel catalog
python tools\run_unreal.py unreal\verify_mission_one.py `
    --expect "vessel catalog verified"

# 6. Cook & package standalone Win64 Shipping executable
& "$env:UE_ROOT\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun `
    "-project=$PWD\unreal\SpaceFighter\SpaceFighter.uproject" -noP4 `
    -platform=Win64 -clientconfig=Shipping -serverconfig=Shipping `
    -cook -allmaps -build -stage -pak -archive `
    "-archivedirectory=$PWD\build\win64-package" -utf8output

# 7. Run automated self-review against the packaged .exe (pure Python PNG check)
python tools\self_review.py --suite core --tag win64_core --app "build\win64-package\SpaceFighter.exe"
python tools\self_review.py --suite campaign --tag win64_campaign --app "build\win64-package\SpaceFighter.exe"
```

## 5. Troubleshooting

- **MSVC C2397 in particle initializers** — UE 5.9's `FRandomStream::FRandRange` returns a double. Explicitly convert size and lifetime to `float` before initializing debris particles in `BattleVFX.cpp`.
- **PowerShell blocks scripts:** Always invoke with `-ExecutionPolicy Bypass` as shown above, or run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
- **Full screen:** the game uses a borderless window only. Two `DXGI_ERROR_NOT_CURRENTLY_AVAILABLE` crash reports pointed at exclusive full screen.
- **UE 5.9 not found:** Set `$env:UE_ROOT` or pass `-UeRoot "D:\Your\UE_5.9\Path"`. Both `tools\run_unreal.py` and `tools\self_review.py` automatically respect `UE_ROOT` and `UE_EDITOR`.
- **Slow first shader compile / cook:** The very first launch or cook compiles D3D12 SM6 shaders and fills `DerivedDataCache`. Subsequent builds are much faster.
- **Antivirus / Windows Defender slowdown:** Adding exclusions for `unreal\SpaceFighter\Intermediate` and `build\` noticeably speeds up C++ compiling and cooking.
- **First run on Windows fails to open `SpaceFighter.exe`:** Make sure Visual C++ Redistributables (2015–2022 x64) are installed — Visual Studio 2022 installs them automatically.
- **Missing ships inside `Content/Generated/`:** This folder is intentionally gitignored; step 4 (`import_fleet.py`) recreates it from `build\published\`.
- **`git pull` hangs at 0% CPU over non-interactive SSH to Windows:** When Git for Windows is configured to use `C:\Windows\System32\OpenSSH\ssh.exe`, nested SSH calls to `git@github.com` deadlock on stdio pipes inside non-interactive Windows `sshd` sessions right after `channel 0: open confirm`. Always run remote pulls with `ssh -n` against the HTTPS URL (`git pull --ff-only https://github.com/Paddy369/space-fighter-3d.git main; git update-ref refs/remotes/origin/main HEAD`) instead of `origin` over SSH. If an earlier `git pull` left stalled processes behind, inspect them with `Get-CimInstance Win32_Process | Where-Object { $_.Name -match 'git|ssh' }` and terminate the hung `git`/`ssh` PIDs.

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
and requires enemy fire (except M4 where escorts may die before firing), a successful escort
and victory across Missions 1–21. After each of Missions 1–3 it restarts, skips
the briefing and destroys the allied fleet to verify defeat. Missions 13–18
are replayed and lost through their own objectives. Finally two
coincident bolts must cross an ally and both hit the target. The check also
validates the first wave's distance, arrival collision state, pulse speed,
seeker steering, rocket acceleration, interception, weapon modes and powerups.
It checks paused menu navigation, cancellation and launch.
Test rosters use unique slot names under `build/flight-user-<FPS>/`. Player slots are named `FleetForMission2` through
`FleetForMission21` in the game's Saved/SaveGames folder. Logs are written to
`build/flight-<fps>.log`.

For a visual check, run `python tools/self_review.py --suite core --tag opening`.
The screenshots use staged positions. Play with a mouse to judge difficulty
and input feel. In tactical view the guns converge at the cursor while the
hull turns. The gold lead ring predicts a moving target's position for the
primary guns. Press Tab or T to cycle the nearest tracked enemies, C for chase view, and
use the wheel to zoom. Bracket keys cycle hulls in FlightRange.

Add `-Capture` to the flight check to render the opening sequences and
combat offscreen. The images go to `build/review/flight-<fps>/`.
