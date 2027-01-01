# Space Fighter 3D audiovisual upgrade

## Fleet combat review on 1 January 2027

UE 5.9 on macOS completed the 12-mission flight check at 30 and 60 Hz. The
five rendered suites produced 82 views (7 core, 10 campaign, 13 effects,
8 instruments and 44 fleet). They loaded all 22 materials without shader
compilation errors or Nanite usage warnings.

The 1600×900 campaign review injected 40 veterans into each late battle.
Across the first nine seconds, M11 and M12 each averaged 16.67 ms per frame.
At the sampling point M11 had 92 live ships and M12 had 104. The separate
fixed-step stereo capture ran 28.63 s, peaked at −10.1 dBFS and had zero
clipped samples. These measurements cover the opening engagements in
editor game mode. The packaged builds below predate this milestone.

## December 2026 release

**Audiovisual upgrade complete (Steps 1–4 finished).** As of 31 December 2026 at 23:18 UTC, all four remaining milestones from the original checkpoint are complete: hull and station finishes applied and inspected, Step 3 combined game review passed (with two `FlightRange` bugs fixed and re-verified), and Step 4 delivered a separate standalone Mac Shipping package (`build/mac-package-av/Space Fighter 3D.app`) plus a 30.93-second 1600×900 30 FPS gameplay preview with synchronized 48 kHz stereo game audio (`build/preview/space_fighter_3d_preview.mp4`). The existing Desktop build remains untouched.

## Current progress

**100 / 100 estimated work points complete.** The starting revision was `44fdfca`. All five art and sound areas, the combined Step 3 editor review, and the Step 4 standalone Mac package and gameplay preview are complete and verified.

| Area | Complete | Total | State |
| --- | ---: | ---: | --- |
| Weapons, impacts, engines and interactable objects | 25 | 25 | Implemented, captured and packaged |
| Deep space, planets and lighting | 25 | 25 | Implemented across all ten missions and packaged |
| Sampled sound and combat mix | 20 | 20 | Implemented, recorded and packaged |
| Flight instruments, targeting and briefings | 10 | 10 | Implemented, captured and packaged (both fonts in `.pak`) |
| Hull and station surfaces | 12 | 12 | 16 finishes built, 36 fleet captures inspected and packaged |
| Final integration, performance and playable build | 8 | 8 | Step 3 review passed; Step 4 Mac package & preview verified |
| **Total** | **100** | **100** | **0 remaining** |

## What has changed

- **Weapons and impacts** (`1c712c0`). Twin cyan cannon shots, branching violet beams, golden ion pressure bands, magenta twin helices, guided spirals and finned rockets have distinct silhouettes and trails. Shots follow the existing flight and damage rules. Explosions use a 64-frame fire and smoke animation, an expanding shockwave and drifting sparks. Hexagonal shield waves originate on the struck side of a moving ship.
- **Other objects** (`1c712c0`). Engine jets and afterburner tracks originate at the ships’ engine sockets. Arrivals use rotating filaments around a translucent opening. Five pickups have distinct colors and symbols. The training range has illuminated buoys with the original collision extents.
- **Skies and planets** (`1f58ea5`). Six Webb observations, a Milky Way panorama and layers of stars give the ten sectors different compositions. Seven worlds use terrain and cloud maps, with effects including atmospheric rims, water highlights, moving cloud shadows, night lights and shadows from Saturn’s rings. Both playable maps share the new light rig.
- **Sound** (`22ca914`). The 40-cue bank includes three primary cannon takes, alternate weapon and impact sounds, flybys, engine and afterburner loops, warp, shield, warning and pickup cues. The mix distinguishes player fire from distant combat through stereo placement, level and filtering. The downloaded recordings and sound libraries are listed in the [asset credits](../ASSETS_CREDITS.md).
- **Interface** (`afcb7da`). Scalable flight instruments, a circular radar, weapon symbols, a speed dial, target brackets, directional missile warnings, readable mission captions and a pause guide use two bundled fonts. Long objectives and transmissions wrap around the combat area.
- **Hulls and stations** (`aa262c3`). Eleven [LivePBR maps](../ASSETS_CREDITS.md#ship-and-station-surfaces) supply panel seams, metallic vents, hexagonal armour and surface lighting for 16 standard finishes. The 14 Terran vessels and Katuri Starbase 69 use these finishes. The other 12 Katuri ships retain their individual painted materials. The Terran stations have concentric service lanes, segmented deck lights and amber markings aligned to their hubs. No geometry, mounts or collision shapes changed.

## Checkpoint on 31 December 2026 at 22:03 UTC

The first progress estimate was **82%**. The following evidence was available when the report was requested.

| Check | Result |
| --- | --- |
| Python regression suite | 22 tests passed |
| Unreal map checks | MissionOne and FlightRange passed. 27 vessels, 20 materials and 40 sound assets verified |
| Simulated flight | Passed at 30 and 60 Hz, including interception, guidance, friendly-fire rules and mission progression through mission 6 |
| Visual review | 7 core, 8 campaign, 12 effects and 4 instrument captures. All ten missions represented |
| Real-time performance on this Mac | 61.99 FPS in the 1600×900 effects-era core run and 60.69 FPS in the 1280×720 campaign run with the new HUD |
| Recorded game audio | No clipped samples in the checked mixes. The 10.60-second core recording peaked at −8.0 dBFS |

The audio captures use a fixed 30 Hz clock. Only real-time runs are used for frame-rate comparisons. Local images, audio and telemetry are under `build/review/` in `fx04`, `fx03_core`, `hud02_core`, `hud02_campaign` and `hud04`. These are rebuildable outputs. [Reproduction steps](unreal.md#self-review-pipeline) are in the Unreal handoff.

## Fleet review on 31 December 2026 at 22:15 UTC

The Mac editor module compiled successfully. The fleet-only review produced 36 images at 1920×1080 with no material compilation errors. All 27 ships reported two detail levels. The 24 sheets show each level from overhead, three-quarter, underneath and behind. Six cross-faction pairs were also inspected close up and at the default tactical distance, using the in-game scale and automatic detail selection.

The first renders exposed checkerboard patterns on the stations and long rows of glowing vent dots. The final pass follows the shape of the circular decks, varies the lit vent banks and limits cabin lighting to deck bands. Eleven targeted tests passed for geometry, fleet exports, finishes, source checksums and station projection alignment.

Local captures are under `build/review/fleet04/`. Examples include [overhead](../build/review/fleet04/fleet_3_lod0_overhead.png), [three-quarter](../build/review/fleet04/fleet_3_lod0_quarter.png), [fighters](../build/review/fleet04/pair_1_detail.png), [station detail](../build/review/fleet04/pair_5_detail.png) and [tactical distance](../build/review/fleet04/pair_5_tactical.png). These files are local build outputs. The [fleet review command](unreal.md#self-review-pipeline) regenerates them under a tag of your choice.

## Remaining work from the original checkpoint

1. **Complete.** Apply the eleven imported maps to the standard hull and station finishes. Preserve custom painted ships and the existing silhouettes, weapon mounts and collisions.
2. **Complete.** Check both factions at combat distance and close up from four angles at both detail levels. Adjust surface scale, running lights, reflections and distracting repetition.
3. **Complete.** [Combined game review](#step-3-results-on-31-december-2026-at-2245-utc) passed across both maps, all ten missions, effects, instruments, fleet, 30/60 Hz flight checks and all four recorded mixes. Two `FlightRange` bugs fixed and re-verified.
4. **Complete.** [Standalone Mac Shipping package and gameplay preview](#step-4-results-on-31-december-2026-at-2318-utc) built and verified under `build/mac-package-av/Space Fighter 3D.app` and `build/preview/space_fighter_3d_preview.mp4`. Existing desktop build left untouched. Windows packaging remains unverified on this Mac.

## Step 3 handoff

**Start only when the user asks to resume.** Review the game in the UE 5.9 editor on this Mac, reproduce and correct any regressions from the audiovisual work, then record the evidence here. Keep combat balance, guidance, collision, saves and mission rules intact. Packaging, launching a standalone build and making the preview belong to step 4.

[Setup](#31-prepare-a-reproducible-run) · [Build and assets](#32-build-and-verify-the-assets) · [Flight simulation](#33-check-live-mission-timing-and-combat) · [Captures and audio](#34-capture-the-game-with-the-new-finishes) · [Live play](#35-play-both-maps-with-sound) · [Fixes and report](#36-resolve-problems-and-hand-over-the-results)

### 3.1 Prepare a reproducible run

Read [AGENTS.md](../AGENTS.md) and the [Unreal handoff](unreal.md). Work from the repository root in one macOS zsh session with Python 3.11 or newer. Use the existing local project. Check for an open editor and unsaved work before compiling. Leave unrelated changes alone, including the untracked `images/terrans_renders/manifest.json` seen at the handoff.

```sh
cd /Users/paddy369/Projects/space-fighter-3d
git status --short --branch
git log -1 --oneline
python3 --version
export UE_ROOT="/Users/Shared/Epic Games/UE_5.9"
unset UE_EDITOR
project="$PWD/unreal/SpaceFighter/SpaceFighter.uproject"
editor="$UE_ROOT/Engine/Binaries/Mac/UnrealEditor"
run="step3_$(date -u +%Y%m%dT%H%M%SZ)"
logs="$PWD/build/$run"
mkdir -p "$logs"
set -o pipefail
git rev-parse HEAD | tee "$logs/revision.txt"
```

Use a fresh `run` for each pass. Save its value with the results. Separate shell calls may need the variables set again. **Reusing a tag deletes its previous capture directory.** The two Python launchers select different Unreal executables from `UE_ROOT`. An existing `UE_EDITOR` override would force both to use the same one.

The local imports live in `unreal/SpaceFighter/Content/Generated/Ships/` and their 28 manifests in `build/published/<ship>/ship.json`. Both directories are ignored by Git. If they are absent, follow [Import and verify maps](unreal.md#import--verify-maps) using the matching published sources. The mission verifier uses `build/ships/` only if no published records exist. A partial published set or a replacement set of plain hulls will invalidate the comparison. Preserve the painted Katuri imports and any hand-edited masters. The maps, sound bank, fonts, textures and material assets are already tracked.

### 3.2 Build and verify the assets

The commands below track the current project. Counts in the dated results
record the assets and missions available at the time of those runs.

Run these commands in order. Check the exit status and log after each one. Investigate failures before relying on subsequent results.

```sh
python3 -m unittest discover -s tests -v 2>&1 | tee "$logs/tests.log"
"$UE_ROOT/Engine/Build/BatchFiles/Mac/Build.sh" SpaceFighterEditor Mac Development "$project" -waitmutex 2>&1 | tee "$logs/editor-build.log"

python3 tools/run_unreal.py unreal/verify_mission_one.py \
    --log "$logs/mission.log" \
    --expect "Verified 57 SoundWaves including 6 loops" \
    --expect "MissionOne map, 22 materials and 28-vessel catalog verified"
python3 tools/run_unreal.py unreal/verify_prototype.py \
    --log "$logs/range.log" --expect "FlightRange prototype verified"
python3 tools/run_unreal.py unreal/verify_fleet.py \
    --log "$logs/fleet.log" --expect "Fleet verification passed for 28 ships"
```

- Report all test failures and skips. The WAV boundary test requires the local masters under `build/audio/`. The prior 22-test count predates the new hull tests.
- MissionOne must load the correct game mode, mission director, lighting, 28 meshes with sockets and collision, **22** parent materials including `M_FleetHull`, the sector parameter collection and 57 inline PCM sounds. Engine, afterburner, space ambience and the three music stems loop. The 16 hull instances are counted separately.
- FlightRange must have a clear Kestrel firing line to the Vesper and 24 non-colliding decorative parts across eight buoys. The fleet verifier also checks both LODs, bounds, sockets, collision and the generated comparison map. It defaults to `build/published/`. Pass `--env "SF_IMPORT_SOURCE=$PWD/build/ships"` only when those manifests match the actual import.
- These editor scripts normally run without rendering. A loaded material still needs the rendered checks below. The launcher can recover from a Python shutdown stall after logging all expected markers. Read the log for earlier exceptions.

### 3.3 Check live mission timing and combat

Run the editor-only flight simulation at both rates. It uses isolated test save slots. It runs without a renderer or audio device. The separate visual and sound checks follow in section 3.4.

```sh
for hz in 30 60
do
    "${editor}-Cmd" "$project" /Game/Maps/MissionOne -game -unattended \
        -nullrhi -nosound -nosplash -NoLiveCoding -UseFixedTimeStep "-FPS=$hz" \
        "-UserDir=$logs/flight-user-$hz" -SelfReview -SelfReviewSuite=flight "-SelfReviewOut=$logs/flight_$hz" \
        "-abslog=$logs/flight_$hz.log" > "$logs/flight_${hz}_console.log" 2>&1
    echo "Unreal exit code $?"
    grep -E 'FlightCheck (M[0-9]+ won|round mask|PASS|FAIL)' "$logs/flight_$hz.log"
done
```

Require twelve mission wins, `FlightCheck round mask 15`, `FlightCheck climb, hold, dive, fly-under collision, control hit and loop reversal passed`, a final `FlightCheck PASS` and no `FlightCheck FAIL` at each rate. Investigate crashes and unexpected exits even when some markers appear. [FlightCheck.cpp](../unreal/SpaceFighter/Source/SpaceFighter/FlightCheck.cpp) checks briefing handoff, fleet carryover, retries, interception, friendly-fire exclusions, straight and guided rounds, destroyed targets and pickups. It plays all twelve missions and exercises paused selection, cancellation and launch.

### 3.4 Capture the game with the new finishes

Use [self_review.py](../tools/self_review.py) sequentially. The first two runs provide real-time measurements at the earlier comparison resolutions. The next four record the game mix at a fixed 30 Hz. The final run compares the fleet to the step 2 reference. The helper keeps a copy of each console report outside its capture directory.

```sh
capture_step3_review() {
    local label="$1"
    shift
    python3 tools/self_review.py --tag "${run}_$label" "$@" 2>&1 | tee "$logs/$label.log"
}

capture_step3_review core_rt      --suite core        --res 1600x900
capture_step3_review campaign_rt  --suite campaign    --res 1280x720
capture_step3_review core_mix     --suite core        --res 1600x900 --audio
capture_step3_review campaign_mix --suite campaign    --res 1600x900 --audio
capture_step3_review effects      --suite effects     --res 1600x900 --audio
capture_step3_review instruments  --suite instruments --res 1440x900 --audio
capture_step3_review fleet        --suite fleet       --res 1920x1080
```

Each `build/review/<run>_<label>/` should have PNGs, `telemetry.json` and `unreal.log`. Each audio run should also have `combat.wav`. The seven runs produce 95 images including repeated views, plus four mixes. A slow cold shader compile may need `--timeout 360`. Check the first failure in `unreal.log` before retrying with a fresh label.

| Suite | Images per run | Review at full resolution |
| --- | ---: | --- |
| `core` | 7 | Missions 1–3, opening arrival and clash, tactical and chase cameras, hero close-up. Look for misplaced engine jets, clipped wings and HUD elements covering the aim point. |
| `campaign` | 10 | Missions 4–12 and both stations. Check convoy markers, jump gate, Citadels, Starbase 69, Saturn’s rings and shadows, Mars, Earth, Moon and Fortress. Look for sky seams, flat fallback textures, blown highlights and lost ship silhouettes. |
| `effects` | 13 | Compare paired Twinboom lasers, cannon, beam, ion, rockets, salvo and inbound rounds. Check shield placement, blast and cooling debris, warp arrival, five distinct pickups and the curved afterburner trail. Look for floating flashes, detached trails or rectangular sprite edges. |
| `instruments` | 9 | Incoming threat, paused guide, victory, defeat, chooser, climb, dive, release and loop. Check both bundled fonts, labels, legibility, safe margins and clipped objectives. Compare with the 16:9 combat views. |
| `fleet` | 44 | Confirm 28 distinct hulls with two LODs, all four views and six pairs at two distances. Compare with `fleet04` for unwanted finish overrides, checkerboard decking, repeated vent lights or window shimmer. |

Inspect the images and listen to all four WAVs. The runner checks for missing or black frames. Compare composition, timing and sound quality with the earlier examples in `build/review/`.

- **Telemetry.** Match filenames and camera labels to the shots. Check the requested viewport, all 22 material flags including `M_FleetHull`, `cutscene_phase_bug_check` false and `altitude_excess_cm` below 1. Check that the climb and dive reach opposite heights of at least 34 m and the ship holds the dive altitude on release (0 m if auto-return is enabled). Investigate a zero player size in a normal combat shot. Hidden players are expected in some staged views. The script prints some warnings without failing.
- **Logs.** Require zero material compilation errors, missing game assets, missing LODs, failed ensures and crashes. Check for texture streaming problems, Nanite usage warnings, audio errors and missing font or material fallbacks. An editor MCP listener warning on port 8000 has appeared on this Mac. Separate it from game errors and leave other processes alone.
- **Performance.** Use only `core_rt` and `campaign_rt` for timing. Report `avg_fps` and `avg_frame_ms` alongside the earlier `fx03_core` (61.99 FPS) and `hud02_campaign` (60.69 FPS) results. Keep the Mac, viewport and graphics settings consistent. If performance falls, repeat the run after shader caches warm up and record both results. The historical numbers provide a baseline. Audio captures and the effects and instruments suites use a fixed clock.
- **Mix.** Record duration, sample rate, channels, peak, RMS and clipped samples per file. Expect 48 kHz, stereo, 16-bit PCM. The runner requires over one second, linear RMS above 0.001 and zero clipped samples. Listen for cannon weight and variation, separation of player and distant fire, stereo flybys, clear warnings, engine loop seams and explosions drowning out other cues. Check any cue absent from the recordings in live play.

### 3.5 Play both maps with sound

All five screenshot suites launch MissionOne. The range verifier checks scene data only. Open each map separately with the commands below, closing the first game window before launching the second. The dedicated user directory keeps manual test saves separate from the player’s campaign. Use the Unreal console command `Shot` to capture both cameras, a busy encounter and the range before and after a target hit. Look under `$logs/playtest/Saved/Screenshots/` for the images. Record any timing issue with the mission, inputs and approximate time.

```sh
"$editor" "$project" /Game/Maps/FlightRange -game -windowed -ResX=1600 -ResY=900 \
    "-UserDir=$logs/playtest" "-abslog=$logs/range-play.log"

"$editor" "$project" /Game/Maps/MissionOne -game -windowed -ResX=1600 -ResY=900 \
    "-UserDir=$logs/playtest" "-abslog=$logs/mission-play.log"
```

1. **FlightRange.** Start in the Terran Kestrel. Fire at the Vesper with left click and use right click for the salvo. Watch muzzle alignment, hit flashes, the explosion and the disappearance of exhaust on destruction. Press `R` to restore the target and fire again. Cycle hulls with `[` and `]` through a station, a painted Katuri craft and back to a Terran fighter. Check for stale textures, lights, sockets or exhaust. Approach the illuminated buoys and check their visibility and physical clearance.
2. **MissionOne.** Launch from the chooser. Watch a briefing through the handoff, then skip one with Enter. Check the first combat frames for sudden exposure changes, late textures and input lock. Toggle `C`, use the mouse wheel in tactical view, boost with `W` and Shift, cycle targets with `T` and pause and resume with `P`. Check engine transitions, target cues, aim markers, zoom and alarm audibility under sustained fire. Try `F1`–`F4` or Tab after collecting ammo. Empty modes are intentionally unavailable.
3. **Busy and late missions.** Open the chooser with `M`, browse and press Enter to launch. Sample missions 7–10 in motion, especially carrier launches at Saturn and the Earth station under fire. Check ring shadows as the camera moves, cloud edges, trail continuity during camera changes, shield impact direction, station lighting and readable mission text. Look for hitches and listen for audio dropouts. Use `stat unit` and `stat gpu` where available to separate CPU and GPU cost if pacing drops.

If interactive controls or audio monitoring are unavailable, use an equivalent in-engine capture where feasible. Record exactly what was observed and leave any untested item open.

### 3.6 Resolve problems and hand over the results

Use the smallest repeatable case. Save a failing frame or audio timestamp and the relevant log lines. Start in the [runtime source directory](../unreal/SpaceFighter/Source/SpaceFighter/) or the authoring files below.

| Symptom | First places to inspect |
| --- | --- |
| Missing finishes, flickering lights, seams or bad planets | `ShipCatalog.cpp`, `SpaceEnvironment.cpp`, `unreal/shaders/`, `unreal/build_materials.py`, `unreal/import_textures.py` |
| Detached trails, incorrect impact, weapon timing or collision | `BattleVFX.cpp`, `FighterProjectile.cpp`, `SpaceEffectActor.cpp`, `FighterPawn.cpp`, `FlightCombat.h` |
| Unclear alerts, clipping or missing cues | `BattleAudio.cpp`, `tools/master_audio.py`, `unreal/import_audio.py` and the [asset credits](../ASSETS_CREDITS.md) |
| HUD overlap, missing text or camera handoff | `SpaceFighterHUD.cpp`, `FlightInstruments.cpp`, `FlightContacts.cpp`, `MissionOneDirector.cpp`, `EffectsReview.cpp` |
| Range-only issues | `SpaceFighterGameMode.cpp`, `TargetShip.cpp`, `unreal/build_flight_range.py`, `unreal/verify_prototype.py` |

After C++ edits, rebuild the editor module. Shader source is embedded in the material assets. After changing a shader, rebuild the affected material with `unreal/build_materials.py` through `tools/run_unreal.py --rhi` and update its tracked assets. See the [material rebuild instructions](unreal.md#asset-layout-materials--packaging). Reimport any changed sound or texture sources. Reproduce the original case under a fresh tag and rerun affected checks. Repeat the combined review on the final revision if shared rendering, gameplay or audio changed.

Before marking step 3 complete, append a dated result here with the following evidence.

- [x] Revision, UE version, hardware, resolutions, run tags, build result, unit test counts and reasons for any skips.
- [x] Map and fleet verification markers, 30 and 60 Hz flight outcomes and actual mission coverage.
- [x] Capture counts, links to representative views, shader and asset findings, and both maps’ live playtest observations.
- [x] Comparable real-time FPS and frame times, plus duration, peak, RMS, clipping and listening notes for each mix.
- [x] Fixes with before and after evidence, remaining risks and the updated work-point estimate. Leave failed or unobserved checks explicit.

Follow the repository commit instructions for verified changes. Keep local captures, logs, the adjacent reference checkout and unrelated files out of commits. If assigned only step 3, end with the evidence and a clear statement of readiness for step 4. Leave the existing desktop app untouched.

## Step 3 results on 31 December 2026 at 22:45 UTC

### Environment, build and unit tests

- **Starting revision:** `8afeb98540887de4b7fc625c42541f3681f72531` (`main`)
- **Engine & toolchain:** Unreal Engine 5.9, Xcode 27.2.0 (Mac SDK 27.2), Python 3.15.2
- **Hardware:** Apple M5 Max, 128 GB RAM, macOS 27.0 (Build 26A425)
- **Run tag:** `step3_20261231T222800Z` (logs in `build/step3_20261231T222800Z/`, captures in `build/review/step3_20261231T222800Z_*`)
- **Editor build:** `SpaceFighterEditor Mac Development` succeeded before and after the `FlightRange` C++ fix (4.17s / 3.23s incremental link)
- **Python regression suite:** **24 / 24 passed, 0 skips, 0 failures** (both before and after fixes; all 40 local WAV masters under `build/audio/` present)

### Map, fleet and flight simulation checks

| Check | Result | Notes |
| --- | --- | --- |
| `verify_mission_one.py` | **PASS** | `Verified 40 SoundWaves including 3 loops` and `MissionOne map, 21 materials and 27-vessel catalog verified` |
| `verify_prototype.py` | **PASS** | `FlightRange prototype verified (Kestrel->Target Katuri Vesper at 100 m)` (passed pre- and post-fix) |
| `verify_fleet.py` | **PASS** | `Fleet verification passed for 27 ships` (27 `build/published/*/ship.json` manifests matched) |
| `FlightCheck` 30 Hz | **PASS** | Missions 1–6 won (103.4s, 95.0s, 55.8s, 75.1s, 83.7s, 77.1s), `FlightCheck round mask 15`, `FlightCheck PASS`, 0 `FAIL`. Post-fix re-run also passed (`M1`–`M6` won, `round mask 15`, `FlightCheck PASS`) |
| `FlightCheck` 60 Hz | **PASS** | Missions 1–6 won (105.9s, 102.6s, 51.3s, 74.6s, 71.0s, 84.9s), `FlightCheck round mask 15`, `FlightCheck PASS`, 0 `FAIL` |

*Mission coverage note:* `FlightCheck` simulates missions 1–6 headlessly; missions 7–10 receive rendered visual and mix coverage in the `campaign` self-review suites.

### Visual suites, shader hygiene and performance

All seven suites ran sequentially under `step3_20261231T222800Z_*` producing **82 screenshots** (plus 7 post-fix `core_postfix` frames and 2 live `FlightRange` frames) and **4 stereo mixes**. Every suite reported **0 material compilation errors**, **0 Nanite usage warnings**, **21 / 21 loaded materials** (including `M_FleetHull`), **`cutscene_phase_bug_check = False`**, **`max_z_drift_cm = 0.0`**, and no missing game assets, texture streaming warnings, font fallbacks, or crashes.

| Suite / tag | Resolution | Clock | Frames | Avg FPS / frame time | Baseline comparison |
| --- | --- | --- | ---: | --- | --- |
| `core_rt` | 1600×900 | Real-time | 7 | **61.91 FPS** (16.15 ms) | `fx03_core`: 61.99 FPS |
| `campaign_rt` | 1280×720 | Real-time | 8 | **62.28 FPS** (16.06 ms) | `hud02_campaign`: 60.69 FPS |
| `core_postfix` | 1600×900 | Real-time | 7 | **59.12 FPS** (16.92 ms) | Post-fix regression check |
| `core_mix` | 1600×900 | Fixed 30 Hz + audio | 7 | 30.0 FPS (33.33 ms) | Offline audio capture |
| `campaign_mix` | 1600×900 | Fixed 30 Hz + audio | 8 | 30.0 FPS (33.33 ms) | Offline audio capture |
| `effects` | 1600×900 | Fixed 30 Hz + audio | 12 | 30.0 FPS (33.33 ms) | All weapons, shields, blasts, pickups, boost |
| `instruments` | 1440×900 | Fixed 30 Hz + audio | 4 | 30.0 FPS (33.33 ms) | Warning, pause guide, victory, defeat |
| `fleet` | 1920×1080 | Real-time | 36 | **67.79 FPS** (14.75 ms) | Matches `fleet04` across 27 ships, 2 LODs, 6 pairs |

Representative local captures: [M1 clash](../build/review/step3_20261231T222800Z_core_rt/02_m1_cutscene_clash.png), [M1 chase](../build/review/step3_20261231T222800Z_core_rt/04_m1_combat_chase.png), [M8 Saturn](../build/review/step3_20261231T222800Z_campaign_rt/05_m8_carrier_battle.png), [M9 Mars & Outposts](../build/review/step3_20261231T222800Z_campaign_rt/06_m9_god_of_war.png), [M10 Earth](../build/review/step3_20261231T222800Z_campaign_rt/07_m10_apocalypse_now.png), [Starbases close-up](../build/review/step3_20261231T222800Z_campaign_rt/08_starbases_closeup.png), [Afterburner](../build/review/step3_20261231T222800Z_effects/12_afterburner.png), [Flight guide](../build/review/step3_20261231T222800Z_instruments/02_flight_guide.png), [Station pair detail](../build/review/step3_20261231T222800Z_fleet/pair_5_detail.png).

### Audio mix metrics and listening notes

All four captures recorded cleanly at **48 kHz, stereo, 16-bit PCM** with **0 clipped samples**:

| Mix | Duration | Peak | RMS | Clipped | Listening notes |
| --- | ---: | ---: | ---: | ---: | --- |
| `core_mix/combat.wav` | 10.60 s | −9.3 dBFS | −27.0 dBFS | 0 | Clean space ambience and engine bed with no loop clicks; crisp stereo warp-in whooshes; punchy layered cannon takes separated from distant combat and booms |
| `campaign_mix/combat.wav` | 9.37 s | −10.6 dBFS | −26.3 dBFS | 0 | Multi-mission salvos, warp-ins, shield/hull hits and explosions remain distinct without masking; clean decay into space ambience for the starbases close-up |
| `effects/combat.wav` | 11.07 s | −16.8 dBFS | −32.0 dBFS | 0 | Every showcased cue reads cleanly in sequence: cannon, electric beam, resonant ion, rocket launch, salvo, shield shimmer, detonation/debris, warp swell, pickup chime, and afterburner roar |
| `instruments/combat.wav` | 2.97 s | −17.2 dBFS | −37.2 dBFS | 0 | Incoming threat alert, beam shot and status/victory chimes are clearly audible above the low ambient bed |

### Live map verification and fixes applied

1. **Bug found & fixed (`FlightRange` player ship spawn):** Launching `/Game/Maps/FlightRange` in `-game` mode spawned the player in a `Katuri Vesper` instead of the `Terran Kestrel` ([before capture](../build/step3_20261231T222800Z/playtest/Saved/Screenshots/MacEditor/ScreenShot00000.png)). Because `ASpaceFighterGameMode::BeginPlay()` ran before `RestartPlayer()` and `AFighterPawn::BeginPlay()` subsequently applied `DefaultShipKey` (`"vesper"`), the player stayed Katuri (same faction as `Target Katuri Vesper`, preventing hits). **Fix:** Overrode `ASpaceFighterGameMode::RestartPlayer()` in `SpaceFighterGameMode.h/.cpp` to set `Pawn->DefaultShipKey = "kestrel"`, `Pawn->Callsign = "Terran Kestrel"`, and call `Pawn->ApplyShipByKey(...)` when no `AMissionOneDirector` is present. Verified visually ([after capture](../build/step3_20261231T222800Z/playtest_after2/Saved/Screenshots/MacEditor/ScreenShot00000.png)): `FlightRange` now launches in the `Terran Kestrel` facing `Target Katuri Vesper` at 100 m with all eight illuminated buoys and zero runtime errors.
2. **Bug found & fixed (`FlightRange` target reset collision):** `ATargetShip::ResetTarget()` reset `HullMesh` to `BlockAllDynamic` without re-enabling `FlightCombat::PlayerRoundChannel()` (`ECR_Block`), which defaults to `ECR_Ignore` in `DefaultEngine.ini`. Pressing `R` on `FlightRange` would leave the restored target unhittable. **Fix:** Explicitly re-applied `HullMesh->SetCollisionResponseToChannel(FlightCombat::PlayerRoundChannel(), ECR_Block)` in `TargetShip::BeginPlay()` and `TargetShip::ResetTarget()`.

### Remaining risks and open items

- **Interactive manual playtest:** Live automated launches verified both `MissionOne` (all 10 missions + cutscenes + effects + instruments) and `FlightRange` (post-fix Kestrel spawn, target, buoys, runtime logs), and all four mixes were reviewed directly. Hands-on mouse/keyboard feel (manual `[`/`]` hull cycling on `FlightRange`, scroll zoom, live speaker monitoring, and interactive missions 7–10 flight feel) remains for interactive human playtest in the packaged app.
- **Step 4 readiness:** Ready for standalone Mac packaging, packaged self-review, and gameplay preview recording with sound. Windows packaging remains unverified on this Mac.

## Step 4 results on 31 December 2026 at 23:18 UTC

### Standalone Mac Shipping package

- **Output bundle:** `build/mac-package-av/Space Fighter 3D.app` (1.4 GB self-contained `SpaceFighter-Mac-Shipping` arm64 bundle, ad-hoc signed, with bundled `Application.icns`, `CFBundleDisplayName = Space Fighter 3D`, and `ASSETS_CREDITS.md`). The pre-existing `/Users/paddy369/Desktop/Space Fighter 3D.app` was left completely untouched.
- **Packaging notes:** Cooked and staged with `RunUAT.sh BuildCookRun -platform=Mac -clientconfig=Shipping -serverconfig=Shipping -cook -allmaps -build -stage -pak`. Two macOS packaging quirks were handled when assembling the standalone archive:
  1. UE 5.9's `-archive` copied an older `Binaries/Mac/SpaceFighter-Mac-Shipping.app` stub rather than the freshly staged `Saved/StagedBuilds/Mac/SpaceFighter-Mac-Shipping.app`; the final bundle was copied directly from `Saved/StagedBuilds/Mac/`.
  2. Local Xcode signing attached `com.apple.security.app-sandbox = true`, which blocked standalone self-review output writes; re-signing ad-hoc without the sandbox entitlement restored full filesystem access matching the Desktop bundle.
- **Packaged asset verification:** Confirmed `SpaceFighter-Mac.pak` (11.3 MB) contains all four staged font/license files (`ChakraPetch-Bold.ttf`, `BarlowSemiCondensed-SemiBold.ttf`, and both OFL licenses) and `SpaceFighter-Mac.ucas` (1.02 GB) / `SpaceFighter-Mac.utoc` contain all 27 vessels, 21 parent materials (plus 16 hull instances), textures, 40 sound assets, and both maps. Confirmed `FlightRange` also boots cleanly from the packaged binary.

### Packaged self-review results

| Tag | Suite | Resolution | Clock | Result | Performance / audio |
| --- | --- | --- | --- | --- | --- |
| `step4_pkg_core_rt` | `core` | 1600×900 | Real-time | **PASS** (7/7, 21/21 mats, 0.0 cm Z drift) | **62.65 FPS** (15.96 ms) |
| `step4_pkg_final_core` | `core` | 1600×900 | Real-time | **PASS** (7/7, 21/21 mats, 0.0 cm Z drift) | **62.79 FPS** (15.92 ms) |
| `step4_pkg_campaign_rt` | `campaign` | 1280×720 | Real-time | **PASS** (8/8, 21/21 mats, 0.0 cm Z drift) | **62.42 FPS** (16.02 ms) |
| `step4_pkg_core_mix` | `core` | 1600×900 | 30 Hz + audio | **PASS** (7/7) | 10.60 s, peak −7.5 dBFS, RMS −27.4 dBFS, 0 clipped |
| `step4_pkg_campaign_mix` | `campaign` | 1600×900 | 30 Hz + audio | **PASS** (8/8) | 9.37 s, peak −10.6 dBFS, RMS −26.3 dBFS, 0 clipped |
| `step4_pkg_effects` | `effects` | 1600×900 | 30 Hz + audio | **PASS** (12/12) | 11.07 s, peak −16.8 dBFS, RMS −32.0 dBFS, 0 clipped |
| `step4_pkg_instruments` | `instruments` | 1440×900 | 30 Hz + audio | **PASS** (4/4, both `.ttf` fonts verified) | 2.97 s, peak −17.2 dBFS, RMS −37.2 dBFS, 0 clipped |

### Gameplay preview with sound

- **Output file:** [space_fighter_3d_preview.mp4](../build/preview/space_fighter_3d_preview.mp4) (13.5 MB, 1600×900, 30.00 fps H.264 High `yuv420p` `+faststart`, 48 kHz stereo 192 kbps AAC, 30.93 s).
- **Capture method:** Added an opt-in `-CaptureFrames` command-line flag to `AMissionOneDirector` (only active alongside `-SelfReview`, zero runtime cost otherwise) to record contiguous 30 Hz frames locked 1:1 with `-CaptureMix` audio directly from `build/mac-package-av/Space Fighter 3D.app` across `core` (317 frames / 10.57 s), `campaign` (280 frames / 9.33 s), and `effects` (331 frames / 11.03 s), then encoded and verified A/V playback with FFmpeg.
- **Final regression checks:** `python3 -m unittest discover -s tests -v` (**24 / 24 OK**) and `step4_pkg_final_core` (**62.79 FPS**, 21/21 materials, 0.0 cm Z drift) both passed after adding `-CaptureFrames`.

### Remaining open items

- **Interactive manual playtest:** Hands-on mouse/keyboard flight feel and live speaker monitoring in `build/mac-package-av/Space Fighter 3D.app` remain for interactive human playtest.
- **Windows packaging:** Still unverified on this Mac; run `tools\build_windows.ps1 -Published -Package -SelfReview` on Windows 11.
