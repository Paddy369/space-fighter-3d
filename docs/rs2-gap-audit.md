# Real Space 2 gameplay gaps and TODOs

Static comparison of the supplied Java checkout `987c72b` with Space Fighter `487d2b0`. No gameplay changes or runtime measurements. This is a backlog for the 2.5D project. Each unchecked item describes work or a decision. **P0** affects basic combat and the opening missions, **P1** affects campaign fidelity, **P2** covers presentation and surrounding features. Keep the existing art, planar flight and modern controls available.

**Source key** — Java filenames below refer to `../real-space-2/src/*.java` from the repository root. UE filenames refer to [the runtime module](../unreal/SpaceFighter/Source/SpaceFighter/). M means `gamemission.java`, D means [MissionOneDirector.cpp](../unreal/SpaceFighter/Source/SpaceFighter/MissionOneDirector.cpp). Numbers after filenames are lines at the revisions above. Ship IDs follow [the existing reference map](art-direction.md). The Java tree includes decompiled and subsequently modified code. Treat quirks marked **verify** separately from design requirements.

## P0 · Interception, aim and projectile motion

- [x] **C1 — Shoot down incoming fire.** Implemented with dedicated `PlayerRound` / `HostileRound` collision channels plus 3D swept relative-motion crossing (`FlightCombat::SegmentsCross`) in `FighterProjectile.cpp`. Only player rounds intercept hostile rounds, consuming both once with an interception spark while suppressing hull damage, kill credit and loot. Verified head-on in front of a hull and at 90° oblique crossings at 30, 60 and 120 FPS in `FlightCheck.cpp`.
- [x] **C2 — Preserve collision exclusions.** Implemented via symmetric `FlightCombat::ConfigureHullCollision` and per-source channels (`PlayerRound`, `HostileRound`, `ECC_WorldDynamic` for allied AI fire). Player rounds hit hostile hulls + hostile rounds and pass through allies/allied fire/parallel volleys; allied AI rounds hit hostile hulls and pass through hostile fire; hostile rounds hit player/allies + player rounds and pass through allied AI fire and own side. Verified at 30, 60 and 120 FPS in `FlightCheck.cpp`. (*Note: Java's destructible planets EC/GC remain tracked in M1, pickups BC in C10.*)

| Source | Eligible contacts in Java | Must pass through |
|---|---|---|
| Player fire ZC | Hostile ships wZ and hostile rounds yZ | Allied ships, allied fire, other player rounds. No direct ZC to planet GC check |
| Allied AI fire IC | Hostile ships and eligible hostile planets GC | All rounds including yZ, player and allies |
| Hostile fire yZ | Player rounds, allied ships vZ, player dZ, eligible friendly planets EC | Allied AI rounds and own side |
| Hostile hulls wZ | Allied hulls and player, proximity logic for EC | Own side |
| Player hull dZ | Hostile hulls, enemy shots, pickups BC | Friendly fire |

- [x] **C3 — Restore the pink boomerang motion.** Implemented in `AIShip.cpp` and `FighterProjectile.cpp`: Grade 2 seekers (Hornet pink, Corsair green, Mite/Sickle red-orange) launch with zero predictive lead, use frame-rate-independent 25 Hz momentum retention (`Alpha = 1 - 0.8^(Dt * 25)`), decelerate through reversals and curl back for their full 4.0 s (100-tick) lifetime without 95°/3.6 s cutoffs, and permanently release guidance if the target dies. HUD threat arrow and Mission 1 caption updated; boomerang reversal and dead-target release verified at 30, 60 and 120 FPS.
- [x] **C4 — Separate straight-shot lead from pursuit.** Implemented `FlightCombat::InterceptStraightRS2` (80% of earliest positive intercept root when scaled time exceeds one 25 Hz tick `0.04 s`, otherwise direct aim) for Grades 1 and 3, while Grade 2 pursuit uses zero lead. Unit-tested for sideways, faster departing and point-blank targets in `FlightCheck.cpp`.
- [x] **C5 — Restore guided AI rockets.** Implemented in `AIShip.cpp` and `FighterProjectile.cpp`: Grade 4 rockets launch along hull/mount heading (outward on stationary stations, angled on wing mounts), attach their target after launch, rotate heading by at most 225°/s (9° per 25 Hz tick = 0.8 of a 32-direction frame) and blend velocity with 80%/20% momentum and curved ember trails. Side-launch curvature verified at 30, 60 and 120 FPS.
- [x] **C6 — Calibrate speed, lifetime and scale together.** Calibrated AI speeds to 1150 cm/s per RS2 unit (Terran G1 Pulse 8050 / 3.2 s, Terran G2 Seeker 6900 / 4.0 s — strictly slower than G1, Katuri G2 Seeker 10350 / 4.0 s, G3 Turret 13800 / 2.2 s, Terran G4 Rocket 8050 / 3.5 s, Katuri G4 Rocket 9200 / 3.5 s) with frame-rate-invariant integration verified identically at 30, 60 and 120 FPS. All of these speeds were later raised by 25% and catalogue weapon ranges by 20% for pacing.

| Java grade | Baseline speed in unscaled units/update | Lifetime | Presentation |
|---|---|---|---|
| 1 straight | Terran 7, Katuri AI 10 | 80 ticks | Green Dart and Kestrel dots, red Anvil pair |
| 2 pursuit | Terran 6, Katuri 9 | 100 ticks | Pink Hornet, green Corsair, red Mite and Sickle |
| 3 straight turret | 12 | 30 ticks | Animated directional pulses, distinct faction variants |
| 4 guided rocket | Terran 7, Katuri 8 | 160 age counts | Directional bodies and smoke. **Verify** both movement and weapon update increment age, implying 80 updates |
| Pilot | 12 plus ship velocity | 30 ticks | Four ammunition modes below |

Colors checked against local sprite assignments and palette samples (`gameapp` 2271–2459). Grades 5 and 6 have beam and branching-shot code in `oWeaponfire`, but no standard ship mount selects them. Do not equate them with the pilot's Beam pickup.

## P0 · Weapon and hull inventory

- [ ] **C7 — Replace the one-profile-per-hull approximation.** *(Partial: per-hull RS2 weapon grades, colors, unarmed transport/utility roles, single-mount alternating cadence, RS2-calibrated fire intervals and `+1.6 s` initial spawn warmup are now implemented in `ShipCatalog.cpp` and `AIShip.cpp`. Remaining: independent per-mount timers on multi-weapon ships, swiveling turrets and destructible station launchers.)* Compare every row below with [ShipCatalog.cpp](../unreal/SpaceFighter/Source/SpaceFighter/ShipCatalog.cpp) and `AIShip.cpp`. Java rolls a timer per mount, initially adding 40 ticks, then retries on cadence even if no target was available. Standard acquisition range is 400 logical units. See `oWeapon` 13–161, 258–301 and `oSpaceship` 647–660.
- [ ] **C8 — Rebalance durability alongside fire rate.** UE adds passive shield recovery after 3.6 s for the pilot and 5.5 s for AI. No comparable continuous refill found in Java. Test hits to kill, shield-break overflow and recovery after disengagement. **Verify** Java zeroes shields before subtracting them on overflow (`oGameObject` 593–625). Preserve deliberate fixes explicitly.

Each mount entry gives count × grade, sprite, damage and repeat interval in ticks. H/S means hull/shield. Contact is base collision damage before remaining shield. Score is the eligible kill value. Rows are extracted from `oSpaceship` 74–468. Pilot damage is overridden at fire time.

| ID and hull | Java lines | Java H/S | UE H/S | Contact | Score | Reference mounts or role |
|---|---|---|---|---|---|---|
| 100 Nymph | 74 | 45/95 | 65/55 | 30 | 0 | No gun |
| 101 Mite | 83 | 50/0 | 50/40 | 30 | 0 | 1× G2 LI 30 @ 50–89 |
| 102 Scarab | 96 | 35/55 | 130/130 | 30 | 0 | 2× G4 RI 30 @ 70–109 |
| 103 Wasp | 112 | 45/0 | 60/45 | 200 | 0 | Contact rammer |
| 111 Sickle | 122 | 80/95 | 210/190 | 50 | 0 | 1× G2 LI 45 @ 30–49 |
| 112 Talon | 135 | 90/110 | 115/105 | 50 | 0 | 2× G4 QI 40 @ 40–69 |
| 120 Manta | 151 | 120/250 | 440/380 | 70 | 0 | 2× G3 MI 50 @ 20–31, 2× G4 RI 45 @ 22–33 |
| 121 Nautilus | 173 | 110/250 | 500/440 | 70 | 0 | 2× G3 MI 50 @ 20–31 |
| 122 Calyx | 189 | 100/160 | 600/520 | 70 | 0 | 2 bays, 8 Mites |
| 123 Chrysalis | 201 | 160/250 | 820/680 | 70 | 0 | 4 bays, 20 Mites |
| 130 Citadel | 216 | 300/500 | 750/550 | 100 | 0 | 2× G3 MI 50 @ 12–16, 4× G4 PI 50 @ 30–54 |
| 131 Starbase | 238 | 300/800 | 2200/1400 | 100 | 0 | No gun |
| 200 Petrel | 242 | 20/50 | 45/35 | 30 | 200 | No gun |
| 201 Dart | 251 | 30/0 | 45/35 | 20 | 200 | 1× G1 WI 30 @ 45–74 |
| 202 Kestrel | 264 | 20/40 | 60/45 | 20 | 200 | 1× G1 WI 30 @ 40–69 |
| 203 Hornet | 277 | 20/40 | 75/55 | 25 | 300 | 1× G2 OI 40 @ 40–69 |
| 210 Atlas | 291 | 60/90 | 120/85 | 50 | 400 | No gun |
| 211 Anvil | 301 | 60/80 | 135/105 | 40 | 500 | 2× G1 LI 45 @ 50–89 |
| 212 Corsair | 316 | 70/30 | 95/75 | 40 | 600 | 1× G2 WI 45 @ 35–64 |
| 213 Bulwark | 332 | 70/100 | 155/130 | 50 | 700 | 2× G4 XI 45 @ 35–59 |
| 220 Lancer | 348 | 80/150 | 380/310 | 70 | 900 | 2× G3 NI 60 @ 22–33 |
| 221 Halberd | 365 | 60/120 | 290/240 | 60 | 800 | 2× G4 XI 45 @ 25–36 |
| 222 Bastion | 382 | 100/220 | 580/480 | 80 | 1000 | 4× G3 NI 50 @ 25–39 |
| 223 Haven | 406 | 70/150 | 700/560 | 70 | 1500 | 1 bay, 5 Kestrels |
| 230 Outpost | 419 | 400/600 | 1400/900 | 100 | 5000 | 1× G3 NI 50 @ 12–16, 4× G4 YI 50 @ 30–54 |
| 231 Fortress | 438 | 600/1000 | 3000/1800 | 100 | 10000 | 2× G4 XI 50 @ 15–19, 2 destructible bays (18 Hornets, 18 Corsairs) |
| 150 KFS Vengeance | 452 | 200/350 | 200/260 | 70 | 0 | 2× pilot barrels; 4 ammo modes + Double Fire |

## P0 · Pilot arsenal, pickups, stations and hull contact

- [x] **C9 — Four pilot weapon modes and Double Fire.** Implemented in `FighterPawn.cpp` and `SpaceFighterHUD.cpp`: selectable Pulse (`F1`, infinite), Beam (`F2`, fast blue-white), Bolt (`F3`, heavy gold) and Rockets (`F4`, explosive with smoke trail), plus `Z`/`X` cycling (with `Tab`/`T` cycling nearest hostile targets), auto-fallback to Pulse on empty ammo, 20 s Double Fire tandem volleys, and the 4-slot bottom-left weapon HUD strip. Verified in `FlightCheck.cpp`.
- [x] **C10 — Powerup drops, drift, wall bounce and expiry.** Implemented `ASpacePowerup` (`SpacePowerup.h/.cpp`) with per-mission RS2 drop tables + pity counter (`round((1 / D) * 1.5)`) on player-credited kills, all 5 RS2 pickups (Shield Boost +35%, Beam +20, Bolt +20, Rockets +20, Double Fire 20 s, ammo cap 200), 30% victim drift, arena bounce, 20 s expiry blink, +500 score, HUD callout banner and blinking yellow radar blips. Verified in `FlightCheck.cpp`.
- [ ] **C11 — Destructible station mounts and carrier launch budgets.** `oSpaceship` 189–238, 406–450 and `oWeapon` 113–128, 224–301 attach station rocket launchers and Fortress fighter bays as collidable child objects (`oGameObject.k`) that can be destroyed independently. Carriers hold exact launch quotas (Calyx 8 Mites, Chrysalis 20 Mites, Haven 5 Kestrels, Fortress 18 Hornets + 18 Corsairs) and reclaim carried fighters between missions (`gamemission` 58–81). UE currently uses fixed 4–6 launch counts and monolithic station hulls.
- [x] **C12 — Hull-to-hull contact damage and shield-break handling.** Implemented RS2 per-hull `ContactDamage` in `ShipCatalog.cpp` and hull overlap exchange + `ApplyContactKnockback` separation with 1.0 s cooldown in `AIShip.cpp` and `FighterPawn.cpp`.

## P1 · Campaign fidelity, worlds, hazards and progression

- [ ] **M1 — Destructible and defendable planets.** `oPlanet` 1–142, `gameapp` 413, 417–422 and `gamemission` 3745–3760 register planets (Sirius Prime, Tarymar, Earth) in `EC`/`GC` with hull/shield health, hit debris and multi-stage destruction cinematics (M1 devastation, M6 defense, M10 Earth destruction epilogue `case 200`). UE planets in `SpaceEnvironment.cpp` are non-collidable backdrop visuals.
- [ ] **M2 — Asteroid / meteor hazards.** `oMeteor` 1–64 and `oSpaceship` 829–844 spawn three meteor grades drifting across sectors that collide with hulls/rounds, enter AI threat avoidance and shatter with distinct explosions. UE has drifting, tumbling asteroid scenery below the flight area. Collision, avoidance and destruction remain open.
- [ ] **M3 — Full 10-mission waypoint AI, threat weighting and carry-over.** *(Partial: RS2 timed trickle spawner implemented for Missions 1, 2, 4, 5 and 6; Mission 3 rebuilt with exact RS2 coordinates and 3 converging reinforcement groups regrouping at the Outpost; fleet carry-over extended across Missions 1–10 and Missions 1–10 covered in `FlightCheck.cpp`. Remaining: Missions 7–10 RS2 scripting fidelity and threat-ratio AI target scoring.)* `oSpaceship` 545–624, 766–865 drives AI via typed waypoints (jump-out with portal flash, patrol loop, hold, dock) and threat-ratio target scoring (HP/DPS × range × priority).
- [ ] **M4 — Four difficulty tiers (Easy / Normal / Hard / Insane).** `gameapp` 937–958 and `gamemission` (`Mission.Q = 0..3`) scale enemy counts, fire pressure and scoring across four difficulties. Missing in UE.
- [ ] **M5 — Player kill-credit scoring and persistent high-score table.** `oSpaceship` 875–926, `oGameObject` 502–505, `hiscoredialog.java` and `hiscorelist.java` award hull score (200–10,000) only for player-credited kills (not AI kills or silent cleanups), plus 500 per pickup, and save local high scores. Missing in UE.
- [ ] **M6 — Menus, pause, mission flow and classic debug cheats.** The campaign chooser, pause guide, retries, victory progression and Earth epilogue are implemented. The original game's difficulty menu and optional debug codes remain outside the current campaign. `gameapp` 605–667, 682–703, 911–960 and `gamemission` `case 100/200/300–303/1101/1200`.

## P2 · Presentation, radar, HUD and audio

- [x] **P1 — Damaged-hull smoke/sparks and shield-flash rings.** Damaged AI and player hulls now emit periodic hull fire/smoke sparks proportional to missing hull (`AIShip.cpp`, `FighterPawn.cpp`), alongside existing shield-ripple rings on shield hits.
- [ ] **P2 — Classic radar details and sector boundary behavior.** `gameapp` 372–394, 540–603 renders a 6×6 grid radar with viewport corners, blinking newly arrived ships (`s < 28`), blinking yellow pickups and hard sector-wall clamping/bounce.
- [ ] **P3 — Background music sequencer and pickup/class audio.** `gamemusicseq.java`, `gamemusicpiece.java` and `gamesoundlist.java` play sequenced music per game state alongside pickup chimes and per-class explosion cues.
- [ ] **P4 — Pilot weapon strip, smoothed damage bar and floating pickup callouts.** `gameapp` 470–530 and `oPowerup` 109–114 show the four-slot ammo strip with pulsing active slot, smoothed hull/shield meter and world-space floating pickup text.
