# Project checkpoint and next steps

## Where to resume

**Playtest the complete 10-mission Realspace 2 campaign in `/Game/Maps/MissionOne` (UE 5.9)**
or launch the standalone macOS Shipping app at `/Users/paddy369/Desktop/Space Fighter 3D.app`.
Open [SpaceFighter.uproject](../unreal/SpaceFighter/SpaceFighter.uproject) — it
boots straight into **Mission One — Defilers** (`MissionOneGameMode`). Press
**Play** to watch the overhead 2D-style opening cutscene over Sirius Prime (or
press **Space** / **Enter** to skip straight into combat), fly the
**KFS Vengeance** (`Katuri Vesper`) on the **2.5D combat plane (`Z = 0`)**
with mouse-on-plane aiming, tactical corner radar, carrier fighter launches,
transport convoys, and press **1–9, 0** (or **PageUp / PageDown**) anytime to
jump to any of the 10 missions through **Apocalypse Now**.

## Last verified checkpoint

- **Full 27-vessel fleet complete.** All 14 Terran (including the orbital
  `Outpost`, 155 m, and `Terran Earth Starbase / Fortress`, 210 m) and 13
  Katuri (including the `Citadel` defender, 140 m, and `Starbase 69`, 195 m)
  vessels have original geometry, LOD0/LOD1, convex UCX hulls, named sockets,
  and editable [Blender masters](../art/ships/). The [reference map](art-direction.md)
  links each vessel to its Realspace 2 atlas coordinates.
- **Portable & Blender verification passed.** `python3 -m unittest discover -s tests -v`
  passes all 8 tests (closed meshes, connected parts, unobstructed firing /
  exhaust / bay rays, LOD ratios, material/triangle budgets, UCX hulls, carrier
  launch vectors). Blender 5.2.5 LTS built, saved, reopened and published all
  27 masters; `blender/verify.py` passed every file under `build/published/`.
- **UE 5.9 authored shaders, 6 worlds, Saturn rings & audio.**
  - `unreal/build_materials.py` compiles 11 procedural/textured materials under
    `/Game/Materials/` (`M_SpaceBackdrop`, `M_SiriusPrime` parameterized for
    all 6 worlds, `M_SaturnRings`, `M_Moon`, `M_StarPoint`,
    `M_PlanetAtmosphere`, `M_PlasmaBolt`, `M_EnginePlume`, `M_WarpPortal`,
    `M_ExplosionCore`, `M_ShieldHit`).
  - `tools/make_planet_textures.py` + `unreal/import_textures.py` generate
    and import 8 seamless equirectangular textures under `/Game/Textures/`
    (`T_SiriusPrime_Color`, `T_SiriusPrime_Clouds`, `T_Tarymar_Color`,
    `T_Centauri_Color`, `T_Saturn_Color`, `T_Mars_Color`, `T_Earth_Color`,
    `T_Moon_Color`).
  - `tools/master_audio.py` and `unreal/import_audio.py` mix and import 40
    sounds, including three cannon takes, positional shots and stereo drive loops.
  - `unreal/fix_ship_materials.py` disables Nanite on all 27 imported ship
    meshes so Blender PBR materials render cleanly in-game (`0` Nanite usage
    warnings).
  - `/Game/Maps/MissionOne` includes an unbound `PostProcessVolume` with locked
    exposure (`min/max = 1.0`, `bias = 0.0`), motion blur disabled (`0.0`), HDR
    bloom (`0.65`, threshold `1.25`), and subtle vignette (`0.24`).
- **Dual-suite visual & telemetry self-review pipeline.**
  `tools/self_review.py` supports `--suite core` (7 shots across Missions 1–3,
  both cameras, and hero close-up) and `--suite campaign` (8 shots across
  Missions 4–10 and colossal starbases close-up) at `1600×900`, verifying log
  hygiene, FPS, Z-drift, loaded materials, and cutscene state transitions:
  - Editor `campaign_pass2`: **62.01 FPS** (16.13 ms), **8/8 PASS**, **0.0 cm** Z-drift, **11/11** materials, **0** compile/Nanite issues, Saturn rings softened (`lum=0.376`).
  - Editor `core_final`: **62.88 FPS** (15.9 ms), **7/7 PASS**, **0.0 cm** Z-drift, **11/11** materials, **0** compile/Nanite issues.
  - Desktop Shipping `desktop_core_10m`: **64.16 FPS** (15.58 ms), **7/7 PASS**, **0.0 cm** Z-drift, **11/11** materials, **0** compile/Nanite issues.
  - Desktop Shipping `desktop_campaign_10m`: **63.17 FPS** (15.83 ms), **8/8 PASS**, **0.0 cm** Z-drift, **11/11** materials, **0** compile/Nanite issues.
- **Crisp 2.5D flight, carrier launches & station clearance.** `AFighterPawn`
  and `AAIShip` stay locked to `Z = 0` with smooth 3D visual banking,
  station-clearance steering around colossal starbases/outposts, outer-ring
  docking for Katuri supply transports (`9,200 cm`), and periodic `Bay_*`
  fighter launches from `Chrysalis`, `Calyx`, and `Haven` carriers. Toggle
  between `Tactical 2.5D` (`-66°`, `30,500 cm` arm, scroll zoom `0.65×–2.20×`)
  and `Action Chase` (`-19°`) with `C`.
- **Complete 10-mission Realspace 2 campaign in `AMissionOneDirector`:**
  1. **Defilers** *(Sirius Prime)* — Citadel orbital pickets, overhead Terran invasion clash, 6 `Wasp` rammers, 5 base-holding allies + `KFS Vengeance`, 3 far attack waves.
  2. **The Gathering** *(Sirius Prime → Jump Point)* — escort 6 staggered allies to the golden Jump Point.
  3. **System's Edge** *(Distant Sirius Prime)* — destroy the armed Terran `Outpost` and reinforcement wings.
  4. **Transport Alley** *(Wolf 359)* — destroy all 10 Terran `Atlas` transports before any escapes through the crimson Jump Point.
  5. **Siege Lines** *(Wolf 359)* — defend against 3 escalating Terran waves up to `Lancer` destroyers.
  6. **Desperate Times** *(Tarymar)* — defend 2 allied `Citadel` outposts against `Halberd` & `Bastion` capital waves.
  7. **Starbase 69** *(Centauri)* — defend `Starbase 69` and escort 12 `Nymph` supply transports (max 6 losses).
  8. **Carrier Battle** *(Saturn + golden rings)* — carrier task-force battle (`Chrysalis`/`Calyx` vs `Haven` carriers launching fighters).
  9. **God of War** *(Mars)* — assault and destroy 3 Terran `Outpost` stations orbiting Mars plus reserve reinforcements.
  10. **Apocalypse Now** *(Earth + Moon)* — destroy the `Terran Earth Fortress`, `Outpost`, and Home Fleet, culminating in the **Grand Finale Cutscene** (orbital bombardment, fleet warp-out, *Realspace 3* epilogue).
- **Upgraded combat HUD & corner radar.** `ASpaceFighterHUD` renders corner-framed
  panels, the bottom-right `184×184 px` tactical radar (`620 m` range) with
  rotating sweep, color-coded Jump Points (M2 gold, M4 crimson, M7 cyan-gold),
  highlighted transport diamonds, station squares with outer rings, multi-station
  integrity bars, `TRANSPORTS` (M4) / `SUPPLIES & LOST` (M7) counters, 4-bar
  status panel (`SHD`, `HULL`, `BST`, `SLV`), and `1–9, 0` mission hints.
- **Packaging & Desktop macOS binary.** `DefaultGame.ini` always cooks
  `/Game/Generated/Ships`, `/Game/Materials`, `/Game/Textures`, `/Game/Audio`,
  `/Game/Maps/MissionOne`, and `/Game/Maps/FlightRange`. Standalone macOS
  Shipping bundle installed at `/Users/paddy369/Desktop/Space Fighter 3D.app`
  with custom KFS Vengeance squircle `Application.icns`, valid `Info.plist`,
  and passing `codesign --verify --deep --strict`.

## Next steps

1. **Interactive playtest & balance pass.** Play Missions 1–10 end-to-end and
   tune wave pacing, transport speed/HP in M4/M7, and colossal starbase shield
   pools.
2. **Audio & Niagara VFX polish.** Add looping engine hum, boost roar, and
   optional Niagara trails/explosions layered over the existing authored shaders.
3. **Windows 11 cook & fleet sheet update.** Cook/package on Windows 11 with
   UE 5.9 + VS 2022, and optionally regenerate `docs/fleet.jpg` to show all 27
   hulls (current sheet shows 25).
