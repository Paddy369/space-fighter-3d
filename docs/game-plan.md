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

- **Full 27-vessel fleet & 4K PBR ship pipeline complete.** All 14 Terran
  (including the orbital `Outpost`, 155 m, and `Terran Earth Starbase / Fortress`,
  210 m) and 13 Katuri (including the `Citadel` defender, 140 m, and
  `Starbase 69`, 195 m) vessels have LOD0/LOD1, convex UCX hulls, named sockets,
  and editable [Blender masters](../art/ships/). All 12 Katuri non-starbase
  vessels and 13 Terran FBX ships (`hornet`–`outpost`) have been refined and
  4K PBR-baked via [the AI + Blender pipeline](ai-blender-pipeline.md), with
  `M_CapitalHull_Master` detail layering applied across all 10 Katuri and Terran
  capitals (`unreal/apply_capital_detail.py`).
- **Portable, AI pipeline & media verification passed.**
  `python3 -m unittest discover -s tests -v` passes all **25 tests** (closed
  meshes, connected parts, unobstructed firing/exhaust/bay rays, LOD ratios,
  material/triangle budgets, UCX hulls, carrier launch vectors, Katuri/Terran
  AI QA & glTF gates, shader/material/texture/font/audio bank contracts, and
  source checksums). `blender/verify.py` passes all 27 published ships.
- **Audiovisual upgrade complete ([full log](av-upgrade-progress.md)).**
  - **21 parent materials** (`unreal/build_materials.py`) + **16 LivePBR hull
    finish instances** (`MI_*` under `/Game/Materials/Hull/`), 6 Webb skies,
    **7 textured worlds** (`Earth`, `SiriusPrime`, `Tarymar`, `Centauri`,
    `Saturn`, `Moon`, `Mars`), moving clouds, Saturn's rings, night lights,
    64-frame ray-marched blast atlas (`T_BlastVolume`), and hexagonal shields.
  - `tools/master_audio.py` and `unreal/import_audio.py` mix and import **40
    inline 48 kHz PCM sounds** (including 3 cannon takes, spatialized weapons,
    flybys, and stereo `Engine`, `Afterburner`, and `AmbientSpace` loops).
  - `unreal/fix_ship_materials.py` disables Nanite on all 27 imported ship
    meshes (`0` Nanite usage warnings).
  - Bundled `Chakra Petch` and `Barlow Semi Condensed` HUD typefaces staged as
    UFS (`Content/Fonts/`) with pause guide (`P`).
- **Realspace 2 combat parity & flight checks ([gap audit](rs2-gap-audit.md)).**
  - Implemented incoming-fire interception, collision exclusions, pink boomerang
    seekers, straight-shot lead vs pursuit separation, guided AI rockets,
    4 pilot weapon modes (`Pulse`, `Beam`, `Bolt`, `Rockets` + Double Fire),
    5 drifting/bouncing powerups, hull contact damage, and Missions 1–10 fleet
    carry-over (`FleetForMission2`–`FleetForMission10`).
  - `FlightCheck` passes headlessly at 30 Hz and 60 Hz through Mission 6.
- **Multi-suite visual self-review & cross-platform Shipping packages.**
  `tools/self_review.py` supports `--suite core`, `campaign`, `effects`,
  `instruments`, and `fleet` (verified 36/36 `terran_fbx_fleet` frames at
  66.63 FPS on macOS, 21/21 materials, 0 compile/Nanite errors).
  - **macOS Shipping app:** built and verified under `build/mac-package-av/`
    and `/Users/paddy369/Desktop/Space Fighter 3D.app`.
  - **Windows 11 Shipping `.exe`:** compiled, imported with all 27 published
    ships, verified, and packaged via `tools/build_windows.ps1 -Published -Package`
    into `build\win64-package\SpaceFighter.exe` (see [Windows 11 guide](windows.md)).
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

1. **Remaining Realspace 2 parity items ([gap audit](rs2-gap-audit.md)).**
   Finish open P0/P1 items: independent per-mount AI timers & durability tuning
   (`C7`/`C8`), destructible station mounts & exact carrier launch quotas
   (`C11`), destructible planets (`M1`), meteor hazards (`M2`), Missions 7–10
   waypoint scripting (`M3`), difficulty tiers (`M4`), high scores (`M5`), and
   title/menu flow (`M6`).
2. **Interactive playtest & balance pass.** Play Missions 1–10 end-to-end on
   both macOS and Windows `SpaceFighter.exe` and tune wave pacing, transport
   speed/HP in M4/M7, and colossal starbase shield pools.
3. **Presentation polish & fleet sheet refresh.** Optionally add background
   music sequencing (`P3`), classic radar polish (`P2`), and regenerate
   `docs/fleet.jpg` to show all 27 current hulls (current sheet shows 25).
