# Space Fighter 3D audiovisual upgrade

## Current phase

**Fleet artwork and inspection complete. Paused before the combined game review.** As of 31 December 2026, steps 1 and 2 are complete at `aa262c3` on `main`. The user asked to wait for further instructions. **Step 3 has not started.** No new Mac package or gameplay video has been made for this revision.

The next agent should read the [step 3 handoff](#step-3-handoff) before starting. The key question is whether the final hulls, lighting, weapons, HUD and sampled sound work together in motion on both maps. The earlier combined runs predate the final hulls. The fleet review isolated ship appearance and ran without sound.

## Current progress

**92 / 100 estimated work points complete.** The starting revision was `44fdfca`. This report counts changes made since the original request. The game already had an earlier set of space materials and sound effects at that revision.

The weights reflect estimated effort and scope. All five art and sound areas have had individual checks in Unreal. The remaining eight points cover the combined review and delivery.

| Area | Complete | Total | State |
| --- | ---: | ---: | --- |
| Weapons, impacts, engines and interactable objects | 25 | 25 | Implemented and captured |
| Deep space, planets and lighting | 25 | 25 | Implemented across all ten missions |
| Sampled sound and combat mix | 20 | 20 | Implemented and recorded |
| Flight instruments, targeting and briefings | 10 | 10 | Implemented and captured |
| Hull and station surfaces | 12 | 12 | 16 finishes built and 36 fleet captures inspected |
| Final integration, performance and playable build | 0 | 8 | Awaiting instructions before the combined recheck |
| **Total** | **92** | **100** | **8 remaining** |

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
3. **On hold.** [Recheck the combined game](#step-3-handoff), including both maps, the campaign, effects, flight guide and recorded audio. Review performance, shader compilation, clipping and missing assets.
4. **Pending.** Build and launch a separate local Mac package, check the packaged assets, and prepare a short gameplay preview with sound. Keep the existing desktop build intact. Windows packaging remains unverified on this Mac.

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

The local imports live in `unreal/SpaceFighter/Content/Generated/Ships/` and their 27 manifests in `build/published/<ship>/ship.json`. Both directories are ignored by Git. If they are absent, follow [Import and verify maps](unreal.md#import--verify-maps) using the matching published sources. The mission verifier uses `build/ships/` only if no published records exist. A partial published set or a replacement set of plain hulls will invalidate the comparison. Preserve the painted Katuri imports and any hand-edited masters. The maps, sound bank, fonts, textures and material assets are already tracked.

### 3.2 Build and verify the assets

Run these commands in order. Check the exit status and log after each one. Investigate failures before relying on subsequent results.

```sh
python3 -m unittest discover -s tests -v 2>&1 | tee "$logs/tests.log"
"$UE_ROOT/Engine/Build/BatchFiles/Mac/Build.sh" SpaceFighterEditor Mac Development "$project" -waitmutex 2>&1 | tee "$logs/editor-build.log"

python3 tools/run_unreal.py unreal/verify_mission_one.py \
    --log "$logs/mission.log" \
    --expect "Verified 40 SoundWaves including 3 loops" \
    --expect "MissionOne map, 21 materials and 27-vessel catalog verified"
python3 tools/run_unreal.py unreal/verify_prototype.py \
    --log "$logs/range.log" --expect "FlightRange prototype verified"
python3 tools/run_unreal.py unreal/verify_fleet.py \
    --log "$logs/fleet.log" --expect "Fleet verification passed for 27 ships"
```

- Report all test failures and skips. The WAV boundary test requires the local masters under `build/audio/`. The prior 22-test count predates the new hull tests.
- MissionOne must load the correct game mode, mission director, lighting, 27 meshes with sockets and collision, **21** parent materials including `M_FleetHull`, and 40 inline PCM sounds. The looping sounds are engine, afterburner and space ambience. The 16 hull instances are separate from the 21 materials.
- FlightRange must have a clear Kestrel firing line to the Vesper and 24 non-colliding decorative parts across eight buoys. The fleet verifier also checks both LODs, bounds, sockets, collision and the generated comparison map. It defaults to `build/published/`. Pass `--env "SF_IMPORT_SOURCE=$PWD/build/ships"` only when those manifests match the actual import.
- These editor scripts normally run without rendering. A loaded material still needs the rendered checks below. The launcher can recover from a Python shutdown stall after logging all expected markers. Read the log for earlier exceptions.

### 3.3 Check live mission timing and combat

Run the editor-only flight simulation at both rates. It uses isolated test save slots. It runs without a renderer or audio device. The separate visual and sound checks follow in section 3.4.

```sh
for hz in 30 60
do
    "${editor}-Cmd" "$project" /Game/Maps/MissionOne -game -unattended \
        -nullrhi -nosound -nosplash -NoLiveCoding -UseFixedTimeStep "-FPS=$hz" \
        -SelfReview -SelfReviewSuite=flight "-SelfReviewOut=$logs/flight_$hz" \
        "-abslog=$logs/flight_$hz.log" > "$logs/flight_${hz}_console.log" 2>&1
    echo "Unreal exit code $?"
    grep -E 'FlightCheck (M[1-6] won|round mask|PASS|FAIL)' "$logs/flight_$hz.log"
done
```

Require six mission wins, `FlightCheck round mask 15`, a final `FlightCheck PASS` and no `FlightCheck FAIL` at each rate. Investigate crashes and unexpected exits even when some markers appear. [FlightCheck.cpp](../unreal/SpaceFighter/Source/SpaceFighter/FlightCheck.cpp) checks briefing handoff, fleet carryover, retries, interception, friendly-fire exclusions, straight and guided rounds, destroyed targets and pickups. It plays missions 1–6. Missions 7–10 receive visual coverage in the campaign suite. State that distinction in the result.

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

Each `build/review/<run>_<label>/` should have PNGs, `telemetry.json` and `unreal.log`. Each audio run should also have `combat.wav`. The seven runs produce 82 images including repeated views, plus four mixes. A slow cold shader compile may need `--timeout 360`. Check the first failure in `unreal.log` before retrying with a fresh label.

| Suite | Images per run | Review at full resolution |
| --- | ---: | --- |
| `core` | 7 | Missions 1–3, opening arrival and clash, tactical and chase cameras, hero close-up. Look for misplaced engine jets, clipped wings and HUD elements covering the aim point. |
| `campaign` | 8 | Missions 4–10 and both stations. Check convoy markers, jump gate, Citadels, Starbase 69, Saturn’s rings and shadows, Mars, Earth, Moon and Fortress. Look for sky seams, flat fallback textures, blown highlights and lost ship silhouettes. |
| `effects` | 12 | Compare cannon, beam, ion, rockets, salvo and inbound rounds. Check shield placement, blast and cooling debris, warp arrival, five distinct pickups and the curved afterburner trail. Look for floating flashes, detached trails or rectangular sprite edges. |
| `instruments` | 4 | Incoming threat, paused guide, victory and defeat. Check both bundled fonts, labels, legibility, safe margins and clipped objectives. Compare with the 16:9 combat views. |
| `fleet` | 36 | Confirm 27 distinct hulls with two LODs, all four views and six pairs at two distances. Compare with `fleet04` for unwanted finish overrides, checkerboard decking, repeated vent lights or window shimmer. |

Inspect the images and listen to all four WAVs. The runner checks for missing or black frames. Compare composition, timing and sound quality with the earlier examples in `build/review/`.

- **Telemetry.** Match filenames and camera labels to the shots. Check the requested viewport, all 21 material flags including `M_FleetHull`, `cutscene_phase_bug_check` false and `max_z_drift_cm` below 1. Investigate a zero player size in a normal combat shot. Hidden players are expected in some staged views. The script prints some warnings without failing.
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
2. **MissionOne.** Watch a briefing through the handoff, then skip one with Enter. Check the first combat frames for sudden exposure changes, late textures and input lock. Toggle `C`, use the mouse wheel in tactical view, boost with `W` and Shift, cycle targets with `T` and pause and resume with `P`. Check engine transitions, target cues, aim markers, zoom and alarm audibility under sustained fire. Try `F1`–`F4` or Tab after collecting ammo. Empty modes are intentionally unavailable.
3. **Busy and late missions.** Use `1`–`9` and `0` for direct selection. Sample missions 7–10 in motion, especially carrier launches at Saturn and the Earth station under fire. Check ring shadows as the camera moves, cloud edges, trail continuity during camera changes, shield impact direction, station lighting and readable mission text. Look for hitches and listen for audio dropouts. Use `stat unit` and `stat gpu` where available to separate CPU and GPU cost if pacing drops.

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

- [ ] Revision, UE version, hardware, resolutions, run tags, build result, unit test counts and reasons for any skips.
- [ ] Map and fleet verification markers, 30 and 60 Hz flight outcomes and actual mission coverage.
- [ ] Capture counts, links to representative views, shader and asset findings, and both maps’ live playtest observations.
- [ ] Comparable real-time FPS and frame times, plus duration, peak, RMS, clipping and listening notes for each mix.
- [ ] Fixes with before and after evidence, remaining risks and the updated work-point estimate. Leave failed or unobserved checks explicit.

Follow the repository commit instructions for verified changes. Keep local captures, logs, the adjacent reference checkout and unrelated files out of commits. If assigned only step 3, end with the evidence and a clear statement of readiness for step 4. Leave the existing desktop app untouched.
