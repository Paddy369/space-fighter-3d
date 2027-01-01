# Project checkpoint and next steps

## Where to resume

Open [SpaceFighter.uproject](../unreal/SpaceFighter/SpaceFighter.uproject)
and play `MissionOne`. The campaign chooser highlights the furthest saved
fleet or **Defilers** on first launch. Browse with the wheel, arrow keys,
Page Up / Down or a row click. Press Enter or click Launch Mission to begin.
Use Space or Enter to skip the briefing. In play, **M** opens the same
chooser and pauses the battle. Back returns you to the previous screen.
Launching a mission resets the score and loads its starting fleet.
The Katuri Vesper remains the campaign ship. Fly the new Terran Twinboom
in FlightRange with **[ / ]** and use its F1 primary to fire both arms.

## Flight depth milestone

**Goal** — Give pilots room to dodge above and below incoming fire while
keeping navigation and objectives easy to follow in both cameras.

- [x] Hold **E** or **Q** to move up or down by up to 36 m. Altitude holds on
  release (`AutoReturnToPlane=0` in `SpaceFighterConfig.ini`) and true 3D hull
  bounds (`HullsOverlap3D`) let pilots fly cleanly under or over enemy hulls.
- [x] Steer, slide sideways and aim with the mouse. Press **X** for a half loop
  that reverses course (`FlipDuration`, `FlipCooldown`, `MouseSlide`).
- [x] Aim from the actual gun sockets, sweep shots in 3D and let guided
  weapons follow changes in height. Straight rounds keep their course.
- [x] Stagger both fleets by up to 24 m above or below the plane. Keep
  stations steady and limit the vertical travel of larger hulls.
- [x] Show signed height above the speed dial, mark the normal plane in
  tactical view and flatten the chase camera to show the space ahead.
- [x] Add tumbling rock clusters below the arena and nearby dust that
  streaks past the ship as it accelerates. The rocks are scenery.
- [ ] **Next playtest goal** — Try dodging the first Twinboom in System’s
  Edge in each camera. Check whether the player can judge a safe gap
  without watching the altitude gauge, then tune the climb and return rates.

## Last verified checkpoint

- **Full 28-vessel fleet & 4K PBR ship pipeline complete.** All 15 Terran
  (including the orbital `Outpost`, 155 m, and `Terran Earth Starbase / Fortress`,
  210 m) and 13 Katuri (including the `Citadel` defender, 140 m, and
  `Starbase 69`, 195 m) vessels have LOD0/LOD1, convex UCX hulls, named sockets,
  and editable [Blender masters](../art/ships/). All 12 Katuri non-starbase
  vessels came through [the AI + Blender pipeline](ai-blender-pipeline.md). All 15
  Terran hulls are authored in code from their concept art and baked to 4K PBR.
  `M_CapitalHull_Master` is shared across all 27 painted
  hulls (`unreal/apply_capital_detail.py`).
- **Portable, AI pipeline & media verification passed.**
  `python3 -m unittest discover -s tests -v` passes all **38 tests** (seven need numpy; closed
  meshes, connected parts, unobstructed firing/exhaust/bay rays, LOD ratios,
  material/triangle budgets, UCX hulls, carrier launch vectors, Katuri/Terran
  AI QA & glTF gates, shader/material/texture/font/audio bank contracts, and
  source checksums). `blender/verify.py` passes all 28 published ships.
- **Audiovisual upgrade complete ([full log](av-upgrade-progress.md)).**
  - **22 parent materials** and a sector lighting collection (`unreal/build_materials.py`) + **16 LivePBR hull
    finish instances** (`MI_*` under `/Game/Materials/Hull/`), 6 Webb skies,
    **7 textured worlds** (`Earth`, `SiriusPrime`, `Tarymar`, `Centauri`,
    `Saturn`, `Moon`, `Mars`), moving clouds, Saturn's rings, night lights,
    64-frame ray-marched blast atlas (`T_BlastVolume`), and hexagonal shields.
  - `tools/master_audio.py` and `unreal/import_audio.py` mix and import **57
    inline 48 kHz PCM sounds** (including 3 cannon takes, spatialized weapons,
    flybys, three stereo drive and ambience loops and three adaptive music stems).
  - `unreal/fix_ship_materials.py` disables Nanite on all 28 imported ship
    meshes (`0` Nanite usage warnings).
  - Bundled `Chakra Petch` and `Barlow Semi Condensed` HUD typefaces staged as
    UFS (`Content/Fonts/`) with pause guide (`P`).
- **Realspace 2 combat parity & flight checks ([gap audit](rs2-gap-audit.md)).**
  - Implemented incoming-fire interception, collision exclusions, pink boomerang
    seekers, straight-shot lead vs pursuit separation, guided AI rockets,
    4 pilot weapon modes (`Pulse`, `Beam`, `Bolt`, `Rockets` + Double Fire),
    5 drifting/bouncing powerups, hull contact damage, and Missions 1–17 fleet
    carry-over (`FleetForMission2`–`FleetForMission17`).
  - `FlightCheck` passes headlessly at 30 Hz and 60 Hz through Mission 17 and tests both dodge directions, altitude hold, 3D fly-under collision clearance, Tab target cycling, altitude separation and paused menu input.
- **Mission grades.** The debrief weights friendly survival at 45%, objective
  integrity at 35% and pace at 20%. The time bonus falls to zero after 180 s
  (300 s from M11). In M13–M17 bonus goals count toward the objective share. Victory earns S at 86%, A at 72%, B at 55%, otherwise C.
  A defeat receives C. The grade does not affect the saved fleet.
- **Visual review and packaging.** The five review suites capture 7 core,
  15 campaign, 13 effects, 9 instrument and 44 fleet views. Earlier macOS
  and Windows Shipping builds predate these changes. Rebuild them with the
  updated 28-ship import before standalone testing.
- **Crisp 2.5D flight, carrier launches & station clearance.** `AFighterPawn`
  and `AAIShip` fly at varying heights with horizontal navigation,
  station-clearance steering around colossal starbases/outposts, outer-ring
  docking for Katuri supply transports (`9,200 cm`), and staggered
  fighter launches from `Chrysalis`, `Calyx`, `Haven` and `Fortress`. Mobile
  carriers stay behind the line while escorts intercept threats and strike
  wings flank priority ships. M8–M17 reinforcements warp in by size. Toggle
  between `Tactical 2.5D` (`-66°`, `40,500 cm` arm, scroll zoom `0.65×–2.20×`)
  and `Action Chase` (`-15°` at level flight, flattening by up to 5°) with `C`.

## Campaign encounters

| Mission | Orders and threats |
| --- | --- |
| 01 Defilers | Defend Sirius Prime through a shorter three-stage attack. Practise strafing against Darts before bombers arrive. |
| 02 The Gathering | Cover departing pairs across the doubled escort corridor. Get at least one ship through and clear the remaining raiders. |
| 03 System’s Edge | Four Terran groups hold the corners of a wide sector. You arrive 490 m from the southeast picket, the fleet’s first fight, while two squads regroup at the outpost under Twinboom cover. |
| 04 Transport Alley | Stop every Atlas. A western Kestrel and eastern Corsair cover successive convoys. Destroy the escorts too. |
| 05 Siege Lines | Break a two-sided Twinboom ambush, then face rocket wings and Lancers. A standalone start provides a five-ship wing. |
| 06 Desperate Times | Keep at least one of two Citadels alive. Bombers give way to Lancers, Halberds and Bastions. |
| 07 Starbase 69 | Deliver at least six of twelve supplies. Twinbooms cross the convoy in the second wave. Protect the base and clear all raiders. |
| 08 Carrier Battle | Destroy three Haven groups. Twinbooms screen the first and last groups. |
| 09 God of War | Destroy all three Mars outposts and their defenders. A breach or the 40-second timer brings Twinboom reserves. |
| 10 Apocalypse Now | Break through the Twinboom pickets. Destroy the fortress, the outpost and the home fleet including its reserves. |
| 11 Crimson Armada | Deep-space fleet battle across the Proxima Rift: 14 local Katuri warships + veterans against three massive Terran armadas (50+ vessels). |
| 12 Apocalypse Outpost | Total war against twin Apocalypse Fortresses, three orbital outposts, and three waves of heavy Terran battlefleets (58+ targets). |
| 13 No One Left Behind | Save at least one of three stranded warships. Each restarts after seven quiet seconds and joins you. Then destroy the hunter carrier. Bonus: sink it before its escort arrives. |
| 14 Three Keys | Capture three warp beacons in any order by holding their rings. Open beacons call Terran patrols. Captured ones bring your reserves. Then beat the counterattack. Bonus: take all three within 110 s. |
| 15 Hunt the Sovereign | Cut the shield tenders and chase a flagship that jumps away at two-thirds and one-third health. A wolfpack joins at the last stop, where you have 100 s. Bonus: destroy every tender. |
| 16 Last Light | Hold Lantern Station for two minutes against attacks from every side. Militia and a relief fleet arrive, then you destroy the command carrier. Bonus: stop the breacher tugs. |
| 17 Crown of Ashes | Break three pylons to open the Crown Fortress shield, then defeat the last armada. Both sides receive fresh fleets. Bonus: stop the reactor tugs. |

Returning mobile allies join the local force through Mission 17. From Mission 13 eight open the
battle and the rest arrive from reserve. Ships still in reserve survive a victory.
Missions with
fleet survival objectives require at least one ally at the end. On victory,
advance with Space or Enter. **R** retries and **M** opens mission selection.

## Flight interface

- **Upgraded combat HUD & corner radar.** `ASpaceFighterHUD` renders corner-framed
  panels, the bottom-right `184×184 px` tactical radar with adaptive/toggleable
  range (`N`: `Auto / 620 m / 1.2 km / 1.6 km`), rotating sweep, class-distinct
  blips (fighters, capitals, ringed carriers, stations, transports) with `^`/`v`
  elevation ticks, color-coded Jump Points (M2 gold, M4 crimson, M7 cyan-gold),
  micro shield/hull bars on damaged/capital ships, signed `ΔZ` on locked targets,
  multi-threat incoming seeker warnings, directional hit flash, multi-station
  integrity bars, `TRANSPORTS` (M4) / `SUPPLIES & LOST` (M7) counters, 4-bar
  status panel (`SHD`, `HULL`, `BST`, `SLV`), and an `M` mission hint.

## Next steps

1. **Remaining Realspace 2 parity items ([gap audit](rs2-gap-audit.md)).**
   Finish open P0/P1 items: independent per-mount AI timers & durability tuning
   (`C7`/`C8`), individually destructible station mounts
   (`C11`), destructible planets (`M1`), meteor hazards (`M2`), Missions 7–10
   waypoint scripting (`M3`), difficulty tiers (`M4`), high scores (`M5`), and
   optional debug commands (`M6`).
2. **Interactive playtest & balance pass.** Play Missions 1–17 end-to-end on
   both macOS and Windows `SpaceFighter.exe` and tune wave pacing, transport
   speed/HP in M4/M7, and colossal starbase shield pools.
3. **Presentation polish & fleet sheet refresh.** Review the adaptive score
   transitions and classic radar polish, then regenerate
   `docs/fleet.jpg` to show all 28 current hulls (current sheet shows 25).
