# Unreal Engine handoff

The [UE 5.9 project](../unreal/SpaceFighter/SpaceFighter.uproject) includes the
`SpaceFighter` runtime C++ module along with Interchange, Python and Editor
Scripting Utilities. Run shell commands from the repository root with the
editor closed.

## Compile the C++ module

On macOS:

```sh
"/Users/Shared/Epic Games/UE_5.9/Engine/Build/BatchFiles/Mac/Build.sh" SpaceFighterEditor Mac Development "$PWD/unreal/SpaceFighter/SpaceFighter.uproject" -waitmutex
```

The module lives under `unreal/SpaceFighter/Source/SpaceFighter/` and provides:

- `UCombatRegistrySubsystem` (`CombatRegistry.h/.cpp`) — per-world flat
  faction ship/round/powerup registry with lazy once-per-frame 2D spatial hash
  grids used by AI targeting, 3D separation, projectile interception, HUD, and
  radar to avoid O(N²) `TActorIterator` scans in 50–90+ ship fleet battles.
- `FSpaceGameConfig` (`GameConfig.h/.cpp`) — loads editable gameplay and
  balance parameters from `unreal/SpaceFighter/Config/SpaceFighterConfig.ini`
  (plus optional overrides in `Saved/Config/SpaceFighterConfig.ini` and next
  to `SpaceFighter.exe`), logs unrecognized INI keys, and reloads on mission
  start, arena reset, or the Options menu **RELOAD CONFIG** button without
  recompiling. Supports `[Player]`, `[Elevation]`, `[Weapons]`, `[Scale]`,
  `[AI]`, `[Difficulty.<level>]`, `[Campaign]`, `[Thrusters]`, and per-ship `[Ship.<key>]` overrides
  for all vessels.
- `FShipCatalog` — all imported vessel specs (including `outpost`,
  `citadel`, `starbase`, and `fortress`), exact Interchange mesh paths,
  faction colors, shields, hull, tuned Realspace 2 speeds, turn rates, and
  weapon stats.
- `ASpaceEnvironment` — a Milky Way panorama, six Webb fields, instanced
  stars, seven textured worlds, a separate moving cloud deck, night lighting,
  atmosphere scattering, Saturn ring shadows and a pulsing jump gate.
  `SpaceDebris.cpp` uses the triplanar `M_Asteroid` shader on 100 clusters of procedurally
  shaped, tumbling asteroids anchored in a fixed 3.4 km belt and the star material on 720 near-field dust
  grains. The rocks stay below the flight area with collision disabled.
- `UBattleVFX` — batches engine exhaust, curved trails, missile bodies,
  muzzle flares, glints and shrapnel into four mesh sections per world.
  `EShotStyle` selects the visual treatment independently of damage, guidance
  and collision. Every shot has a hard core of at least 2.5 pixels, a saturated rim and
  its own outline. `M_PlasmaBolt` is premultiplied, so a shot also covers a bright sky.
  Hostile fire is red to amber and friendly fire cyan to violet. Rounds that track the
  pilot pulse, and allied fire is drawn at 68%. `Strike` marks a hit: sparks along the surface normal and a cooling scorch on a hull.
  On a shield, `ShieldSkin` lays `M_ShieldSkin` over the ship's own mesh as an overlay, so the cells follow the hull. CPD 24–31 carry
  the contact point, age, colour and collapse, and the overlay is removed a second later. `Muzzle` gives every weapon its own flash: a star, a ring, side vents or a
  backblast. `Wreckage` throws tumbling splinters in the paint of a lost ship, which cool for up to nine seconds (150 at most). The `ProceduralMeshComponent` plugin must be enabled.
- `ASpaceEffectActor` — warp apertures with a hairline rim and broken inner rings, and explosions from a 64-frame fire and smoke sequence. Length, ring and chained
  secondary blasts depend on the scale: rockets pop in about half a second, heavy ships burn for
  two. `ASpacePowerup` draws five camera-facing acquisition symbols.
- `UBattleAudio` — a bank of 99 PCM sounds with alternate takes,
  spatial placement, distance filtering and close-pass flybys. Explosions have four sizes, and
  far ones arrive late. Every sound runs through the `Battle`, `Cockpit`, `Music` or `Voice`
  submix in `/Game/Audio/Mix` into one limited master. `Sting` plays a musical accent on the beat. Radio lines
  duck the battle, and a failing hull muffles it under a heartbeat. Source credits
  and recording details are in [the asset manifest](../ASSETS_CREDITS.md).
- `ShipParts.cpp` — gun batteries, drives and launch bays of large hulls, built from the
  `Weapon_`, `Engine_` and `Bay_` sockets. Hull hits near a part wear it down. A lost battery slows
  the fire, a lost drive slows the ship, and a carrier without bays cannot launch. The target lock
  marks every part, and CPD 8–23 holds the latest four wounds for `HullState.ush`. Tune it with the `Part*` keys under `[AI]`.
- `Gamepad.h/.cpp` — the gamepad layout, menu buttons, stick curve and rumble. `AFighterPawn::ReadPadAim`
  drives the normal cursor aim with the right stick and adds the aim assist. The `flight` check simulates the
  sticks. Nobody has tried it with a physical controller yet, so check the feel and the rumble first.
- `Epilogue.cpp` — the ending after M18: the Crown, the flight home and the grade list. The `comms` suite captures it as `08`–`12`.
- `BossAttacks.cpp` — the broadside and the shockwave of the large bosses. A shockwave only hits at its own height.
- `BonusGoals.cpp` — the optional goal of M1–M12: losses, kills by the pilot, stations or time. `LateMissions.cpp` sets the later ones.
- `SafeSave.h/.cpp` — every save has a checksum and a second copy, `<slot>_Copy`, read when the main file is damaged.
- `Hazards.h/.cpp` — mines and ion storms. The `MineFields` and `Storms` tables place them per mission.
  Only the pilot or a shot sets off a mine, its blast hurts everyone. Storms drain all moving ships.
- `SolidRocks.h/.cpp` — large solid rocks at flight height, placed by the `Sites` table. They block rounds, beams
  and lines of fire on `FlightCombat::RockChannel()`, and every AI ship steers round them in `AvoidRocks`. A ship
  that would appear inside one is moved aside and logged (`moved ... off a rock`), so check that log after moving
  a site or a fixed spawn. `RockShape.h` holds the carved form they share with the belt, and `RockCheck.cpp` the
  `flight` fixtures for cover, contact and avoidance.
- Frame cost: `AMissionOneDirector::LoadFleetHulls` keeps the hulls of the mission loaded (Syrrith and Ozuun only from
  M19 on and in the modes), because a class that first appeared in
  battle used to stall it for 8 to 27 ms. Rounds and effects are plain actors without a pool. In M12 and M18
  they take about 0.1 ms of a rendered frame and 3.4 ms at worst.
- `PilotHulls.h/.cpp` — the three ships the pilot can fly, their factors on the `[Player]` values, the saved
  grades (`UCampaignRecord`) and the unlocks. `-FlightHull=mite` with `-FlightOnly=N` samples another ship.
- `EndlessMode.cpp` — The Long Night, menu entry 22 (`MissionMenu::Endless`). Builds waves from a growing
  budget, from wave six every third one Syrrith and the next Ozuun, and saves the five best runs as `UEndlessRecord`. `MissionMenu::Count` covers only the campaign.
  The extras follow the campaign, so their numbers move when a mission is added.
- `CustomBattle.h/.cpp` — Custom Battle (`MissionMenu::Custom`, entry 24): the setup rows in the chooser, their
  save slot, and the waves, bought and warped in by `BuyShips` and `SpawnWave` of `EndlessMode.cpp`. Sample a
  setup with `-FlightOnly=24 -FlightBattle=7,4,1,3,5,2,1` (sector, fleet, enemy, force, ships, waves and Rook, from zero).
- `WarMap.cpp` — draws the mission chooser: the list, the star map and the orders. `MissionMenu.h` holds the
  layout and the `Route` of map positions, one for each campaign mission. Sector labels are in `Places`.
- `ShipArchive.h/.cpp` — the Ships page of the chooser. Shows the real hulls on a stage high above the battle
  through the cutscene camera and gives the view back when it closes. Numbers come from `ShipCatalog`, roles,
  weapon names and background lines from `Entries`. Keep the weapons aligned with `AAIShip::FireAt`. Further
  pages go into `MissionMenu::EPage` and `PageNames`.
- `FlightSchool.h/.cpp` — Flight School (`MissionMenu::School`, entry 23): thirteen lessons that wait for
  their controls, and the lesson card on the HUD. The headless `flight` check runs `ModesCheck.cpp`: it flies
  the lessons, sets up, wins and loses a custom battle, and opens every ship in the archive (only this part
  with `-FlightOnly=23`).
- `PilotRefits.h/.cpp` — the ship refits offered after a victory: the catalogue, the offer for each
  mission, the choice and its cards. `AFighterPawn::ApplyConfig` applies them, `UFleetCheckpoint` saves them.
- `Elites.cpp` — Wardens and Duelists from M6 on (wave 3 in The Long Night). Each hostile ship is considered once
  on arrival, with at most one Warden and one Duelist alive, or two Duelists from M11. `CheckElites` tests the shelter.
- `AcePilot.cpp` — Lieutenant Rook. The `Visits` table sets mission, arrival time and toughness.
  He only hunts the pilot, rolls away when hit and warps out at 30% hull, except in M18.
- `UCommsSubsystem` — voiced radio messages with a face cam. `Say` queues a story line,
  `Chatter` plays one only on a free channel. `CommsPanel.cpp` draws the speaker, whose mouth
  follows `CommsTiming.inl`. The lines are in `CommsScript.h`, and the director speaks
  `M<mission>_<moment>` through `Story`.
- `AFighterPawn` — 2.5D fighter with vertical dodging, pitch and turn
  banking, height-aware mouse aiming, `A`/`D` slides, `W`/`S` thrust/brake,
  the `X` loop reversal, afterburner boost (`Shift`), `Tactical 2.5D` / `Action Chase`
  camera toggle (`C`), scroll-wheel tactical zoom (`0.65×–2.20×`), decaying
  camera shake, dual-cannon convergence, Overcharged Twin Salvo, target lock
  cycling, `M_EnginePlume` exhausts, SFX playback, and hull cycling.
- `AFighterProjectile` — 3D faction-safe bolts using
  `M_PlasmaBolt` with configurable scale, damage, and hit confirmation.
- `AAIShip` — 2.5D AI vessels with cosmetic banking, station-clearance
  avoidance, supporting `Patrol`, `HoldBase`, `EscortToJump`, `TransportRun`
  (with Starbase 69 outer-ring docking), `StationaryOutpost` (360°
  multi-socket firing), `Combat`, `Rammer` (`Wasp`), and `Retreat` behaviors,
  plus coordinated escort and strike launches. See `FleetTactics.cpp` for
  formation steering, targeting support, hangar timing and capital wrecks.
  Fires walk along a dying capital, then `BreakHull` swaps in two `M_WreckHull` halves
  that drift apart and burn away. Light craft break at once and their halves tumble. Only the wreck itself moves in slow motion.
- `AMissionOneDirector` — orchestrates the **21-mission campaign**
  (Realspace 2 Missions 1–10 plus the large-scale fleet battles M11
  *Crimson Armada* and M12 *Apocalypse Outpost*, and the scripted M13–M18
  in `LateMissions.cpp`) with overhead 2D-style
  warp-in cutscenes, skip/advance (`Space`/`Enter`), mission selection (`M`),
  multi-station objective tracking, transport convoy victory/defeat rules
  (M4 & M7), and the **M10 Apocalypse Now orbital bombardment cutscene**.
- `LateMissions.cpp` — the M13–M18 part of `AMissionOneDirector`. `AddGoal` and
  `ResolveGoal` drive the HUD objective list, `After` queues timed events,
  `WarpGroup` brings in either side and `CallReserve` deploys waiting veterans.
  `WarpGroup` adds Terran ships in proportion to the returning fleet.
  `ASpaceEnvironment::SetBeacon` draws the capture rings. AI pilots avoid
  targets whose `IncomingDamageMultiplier` is below 0.4.
- `SecondActs.cpp` — the turns in M3 (the courier), M6 (the shuttles) and M9 (the Ares guns), each with its own
  optional goal. The `parts` suite captures the guns as `13` and `14`.
- `Interlude.cpp` — the scenes before M3, M8, M13, M18, M19 and M21, one camera move per spoken line. They play when the
  campaign advances or a mission is launched from the list, not on a retry. The `comms` suite captures them as `13`–`25`.
- `Career.h/.cpp` — the service record: lifetime numbers and the `Medals` table, saved in `UCampaignRecord`.
  The page is the `Career` tab of the pause menu. Add a medal by adding a row with its condition.
- `SafePassage.cpp` — M17: linking up with the defecting ships, the escort and the jammed gate.
- `FirstContact.cpp` — M19–M21: the seed ships, the two flagships and the choice between the Tree and the Stone.
  Four sides can meet, so compare with `Factions::IsFoe`. `MissionMenu::Finale` (18) ends the war and plays the epilogue.
- `ATargetShip` — destructible/respawnable target used in `FlightRange` with
  `M_EnginePlume` exhausts and shockwave explosions.
- `ASpaceFighterHUD` — native-resolution type, mission and station status,
  timed warnings, segmented gauges and a tactical radar with faction,
  transport, pickup and jump point markers. The target lock follows projected
  ship size. Press `Esc` (or `P`) in `MissionOne` or `FlightRange` to pause
  and open the interactive menu (Resume, Restart/Reset, Mission Select,
  rebindable Key Bindings, Audio/Camera/Display Options, and Quit).
  `USpaceMenuSubsystem` (`GameMenu.h/.cpp`) persists bindings and options to
  `SpaceFighterUserSettings`. `Content/Fonts` is staged as UFS with the
  typeface licenses.
- `ASpaceFighterGameMode` / `AMissionOneGameMode` — map-appropriate ship
  spawning (`KFS Vengeance` in `MissionOne`, `Terran Kestrel` in `FlightRange`)
  and `ResetArena()`.

## Import & verify maps

Use **one** of these sources. The launcher imports every directory containing
a `ship.json` in the selected build tree. Publishing one ship leaves previous
packages for other ships in that tree intact.

| Source | Preparation | Import command |
| --- | --- | --- |
| Authored ships | [Publish them](ship-pipeline.md) to `build/published/` | `python3 tools/import_unreal.py --published` |
| Portable stand-ins (not the current designs) | `python3 -m fleet` creates `build/ships/` | `python3 tools/import_unreal.py` |
| Custom / single-ship round trip | Pass `--source <dir>` or set `SF_IMPORT_SHIP=<key>` | `python3 tools/import_unreal.py --source build/roundtrip/published` |

If Unreal is installed in a custom location, set `UE_EDITOR` to the full
path of the `UnrealEditor-Cmd` executable. `tools/run_unreal.py` runs any
editor Python script unattended with `-ExecutePythonScript`, verifies expected
log markers, and recovers cleanly if UE 5.9 stalls during Python interpreter
shutdown after saving.

The game media is checked in. Rebuild the sources only when editing them.
The texture baker uses Swift with AppKit on macOS and FFmpeg. The sound
mastering step also needs NumPy and SciPy. To rebuild only sky or planet
maps, append `sky` or `worlds` to the texture baker command. Use `effects`
for the utility textures. The C++ baker ray-marches fire and smoke once,
outside the game, and pipes the resulting RGBA atlas to FFmpeg.

```sh
python3 tools/fetch_media_assets.py planets nebulae sfx hulls
swiftc -O tools/build_media_textures.swift -o build/sf_build_textures
build/sf_build_textures build/downloads build/textures
c++ -O3 -std=c++17 tools/bake_explosion.cpp -o build/bake_explosion
build/bake_explosion 512 | ffmpeg -f rawvideo -pix_fmt rgba -s 4096x4096 -i - -frames:v 1 -y build/textures/T_BlastVolume.png
python3 tools/master_audio.py
python3 tools/run_unreal.py unreal/import_textures.py --log build/ue-tex.log --expect "SpaceFighter textures"
python3 tools/run_unreal.py unreal/import_audio.py --log build/ue-audio.log --expect "Imported 99 SpaceFighter audio assets"
# Radio: voices and mouth shapes, then faces, then the import. Needed only after editing CommsScript.h or the faces.
python3 tools/build_comms.py path/to/kokoro
SF_PYTHONPATH=path/to/scikit-image blender -b --factory-startup --python-exit-code 1 --python blender/comms_portraits.py
python3 tools/run_unreal.py unreal/import_audio.py --env SF_AUDIO=voice --log build/ue-voice.log --expect "radio lines"
python3 tools/run_unreal.py unreal/build_materials.py --rhi --log build/ue-mats.log --expect "Built 24 SpaceFighter materials"
# After editing one .ush file only: swap its code without rebuilding the graphs.
python3 tools/run_unreal.py unreal/build_materials.py --rhi --env SF_REFRESH_SHADERS=Capital --log build/ue-mats.log --expect "Refreshed shaders: Capital"
python3 tools/run_unreal.py unreal/apply_capital_detail.py --env SF_CAPITAL_SHIP=painted --log build/ue-painted.log --expect "Applied shared hull shader to"
python3 tools/run_unreal.py unreal/fix_ship_materials.py --log build/ue-fix-nanite.log --expect "Disabled Nanite on"
python3 tools/run_unreal.py unreal/review_fleet.py --env SF_REBUILD_REVIEW=1 --log build/ue-review.log --expect "Saved true-scale fleet comparison"
python3 tools/run_unreal.py unreal/verify_fleet.py --log build/ue-verify.log --expect "Fleet verification passed"
python3 tools/run_unreal.py unreal/build_mission_one.py --log build/ue-m1-build.log --expect "Saved playable MissionOne"
python3 tools/run_unreal.py unreal/verify_mission_one.py --log build/ue-m1-verify.log --expect "vessel catalog verified"
python3 tools/run_unreal.py unreal/build_flight_range.py --log build/ue-range.log --expect "Saved playable FlightRange"
python3 tools/run_unreal.py unreal/verify_prototype.py --log build/ue-proto.log --expect "FlightRange prototype verified"
```

### Twinboom and mission selection

The chooser opens at startup with the furthest saved mission selected.
The campaign briefs and shared click regions live in `MissionMenu.h`.
Opening it during combat freezes the battle. Back restores
the previous pause state, and launching restores the selected checkpoint.
In FlightRange select the Terran Twinboom with the brackets. Its F1 primary
fires two continuous beams from the arm sockets. Each four-second burn
sweeps with the ship, followed by two seconds of cooling. Each beam reaches
459 m and stops at the first opposing hull. Contact deals 15 damage per
second per arm for AI ships and 42 for the pilot before Double Fire.
The white core, red corona and ripples are shader style 8 in `Projectile.ush`.
Rebuild with `--env SF_MATERIALS=plasma_bolt` and `--rhi`. To import only
the new 48 kHz master use `--env SF_AUDIO=SFX_TwinLaser` with the audio
importer after preparing the bank.

### Fleet tactics and weapons

The AI Twinboom seeks a 288–402 m firing band. Its 0.6 s charge locks the
target's altitude. During the four-second sweep each beam bends toward the same
target at `TwinLaserTrackingDeg` (14°/s) on top of the hull's turn. It then peels away for 1.4 s.
The charge and peel share the two-second cooldown. The beam duration stays
fixed to the shared audio master. A pilot in FlightRange fires immediately.

The AI has three layers. `UFleetCommandSubsystem` (`FleetCommand.cpp`) plans for
each fleet every 0.4 s. `AcquireTarget` scores targets for each ship, and
`SteerCombat` flies its role.

**Wings.** The commander groups interceptors, strike fighters and bombers into wings
of up to five. It scores targets by distance, damage, nearby cover, the threat to
friendly capitals and how many wings already chase them. A wing closes up for at
most 10 s while it advances, or attacks at once when hit. The front ships ease
off so everyone reaches weapon range together, from bearings up to 55° apart.
Survivors of broken wings join another. New carrier craft join after launch.

At most `PilotAttackerBudget` (10) enemy points target the pilot at once. Light craft
count 1, large ships and stations 3. Surplus attackers turn on the fleet instead. The
difficulty level scales it. `-FlightOnly=12` on a `flight` run samples one mission with a typical
returning fleet (add `-Difficulty=1` to `4` for the level), and logs the lowest hull and mean pressure on the pilot.

**Capitals.** `RingBearing` closes to a broadside orbit at 60% of weapon range (50%
for Halberd and Lancer) and never drifts away. Escorts leave their anchor once a target
is within 1.5× range. Mobile carriers still aim to hold 280–360 m.
Manta, Nautilus, Bastion, Halberd and Lancer also light a short afterburner push
(`PushAttack`) for the last stretch into range: 2.2× their top speed for 2.5 s, about
every 13 s while their shield holds above 30%. Tune or disable it with
`CapitalPushSpeed`, `CapitalPushDuration` and `CapitalPushCooldown` under `[AI]`.

**Stand-off.** `HoldStandoff` limits each ship's closing speed so it runs out
`StandoffDistance` (90 m) from the hull of any enemy, not just its target, and backs the
ship off inside that. Light craft turn the lost speed into a slide around the enemy.
Attack patterns use the same `HoldDistance`. Wasps, convoys and retreating ships ignore it.

**Ships.** Patrols and regrouping groups break off to fight once an enemy comes within 90% of
weapon range or hits them. Light base defenders dogfight inside their perimeter.
Interceptors veer off for about a second, then commit to another attack run.
Bombers keep firing until about 30 m outside the stand-off and then pull out. Light craft dodge when hit, and about
half peel back toward a friendly capital for 2–3 s when their shield breaks (30% of
carrier craft), at most every 9 s. Wasps spiral into contact and transports jink.

The `flight` check covers a head-on duel, a scattered wing that must attack together and
a capital duel that must push in and stay in range. The duels also fail if a ship
crowds an enemy inside 85% of the hold distance.

Each launch starts with a 0.70 s bay signal. Craft clear the hull for 0.75 s.
One active escort stays near its carrier and engages threats within 300 m of it.
The rest strike. Launched craft get `CarrierCraftSpeed` (1.25×)
and `CarrierCraftFireRate` (1.2×). Fortress uses four radial offsets at 72% of its hull extent.

| Hangar | Reserve | Burst | Active | Stagger | Cooldown |
| --- | ---: | ---: | ---: | ---: | ---: |
| Calyx | 12 | 2 | 6 | 0.35 s | 9.5 s |
| Chrysalis | 24 | 4 | 8 | 0.28 s | 10.5 s |
| Haven | 18 | 3 | 7 | 0.45 s | 10 s |
| Fortress | 24 | 4 | 8 | 0.30 s | 12 s |

The `[Ship.<key>]` sections in `SpaceFighterConfig.ini` control these defaults.
The `[AI]` limits block launches at 24 active bay craft or 64 living faction
ships. Missions can still spawn scripted waves. Stations signal breaches at
66% and 33% combined health. Fortress scrambles up to four reserve craft
at the first breach, subject to the same caps.

Beam can pass through one ship up to 20 m long at 65% remaining damage.
Ion Bolt deals 1.55× shield damage and delays recharge. Rockets tighten their
turn on approach and splash hostile ships within 11.5 m. The HUD highlights
locks, limits ordinary fighter bars to the eight closest damaged craft within 420 m and briefly retains lost health
on its gauges. See [campaign grading](game-plan.md) for debrief scoring.

### Vertical evasion & 3D hull collision

Hold **E** to climb or **Q** to dive (rebindable in the Key Bindings menu). The
pilot moves at up to 66 m/s vertically, easing into a limit of ±45 m. By default
(`AutoReturnToPlane=0` in `SpaceFighterConfig.ini`), releasing **E** or **Q**
briefly coasts before holding the resulting altitude
(set `AutoReturnToPlane=1` to restore automatic return to `Z = 0`). Ship-to-ship
contact uses 3D oriented ellipsoid bounds (`FlightCombat::HullsOverlap3D`) with
real per-ship vertical thickness, while hull collision channels ignore each
other so pilots can fly cleanly underneath or over capital ships without
invisible convex-hull snags. The speed dial reports horizontal speed. Cyan and
amber show height above and below the normal plane, locked targets show signed
`ΔZ`, and radar blips display `^`/`v` elevation ticks. Tactical view marks the
normal plane beneath your ship, locked target, and Twinbooms. Chase view
sits at `-10°` and flattens to `-7.5°` away from the centre plane to show what is ahead.

Mobile AI use faction-separated elevation bands and drift within ±30 m so
friendly and hostile formations naturally space out vertically. Bigger hulls
stay closer to the centre band. Stations and pickups stay level. Mouse aim
uses the height of a nearby hull or lead point under the cursor. Keyboard and
unaimed chase fire can converge on a target within 12° of the heading. Straight
weapons commit at launch. Seekers and guided rockets steer through changes of
altitude. `FlightCombat.h` defines the limits and 3D intercept calculations.

### Difficulty

`FSpaceGameConfig::Reload` multiplies the loaded values by the selected
`[Difficulty.<level>]` section, so a change waits for the next mission start, restart or
**RELOAD CONFIG**. Easy has no section and keeps the base balance. The choice is saved with
the other options. Use `AAIShip::SetDurability` for scripted health so it scales too.

## Self-review pipeline

The `core` suite captures missions 1–3, both cameras and the hero ships.
The nineteen `campaign` frames cover missions 4–21 and the starbases. M11 to M21
each start with a synthetic 40-ship veteran fleet. The runner reports the
first nine seconds of frame times separately for each battle. Use real-time
runs for timings and fixed-step audio runs for the mix. The `effects`
suite takes thirteen shots of the actual weapons, incoming rounds, shield,
blast, cooling cloud, warp arrival, pickups, afterburners and the paired Twinboom lasers. The `instruments`
suite checks the incoming warning, pause guide, victory, defeat and mission
selection screens, two flight school lessons, the custom battle setup and its battle, two ships in the archive, a tactical climb, a chase dive, release at the configured
hold or return setting and the top of a loop reversal. The headless `flight` check also exercises a mid-climb
release and late-battle E/Q dodges and the loop reversal. Its watchdog from M12 on allows 360 s and checks
for 60 s without a kill. These limits apply only to the automated pilot.
The `projectiles` suite shows every shot at tactical and wide zoom over dark and bright
skies, shield and hull impacts, five explosion sizes and a breaking carrier. Run it at
2560×1440 after any weapon or effect change.
The `fleet` suite captures 48 sheets of up to nine ships apiece, with overhead,
three-quarter, underside and rear views at both detail levels. It also
captures six Terran and Katuri pairs close up and from tactical camera
distance. Only the sheets use normalized ship sizes and forced LODs.
The `parts` suite shoots a Bastion and a Haven apart, then shows the sector hazards, boss attacks, solid rocks and elites. The `comms` suite shows the face cam in a cutscene, both flight views and the debrief.
Outputs default to 1600×900
under `build/review/<tag>/`. Add `--audio` to record `combat.wav` and check
the mix for silence and clipped samples. Audio, instrument and effects captures use a
fixed 30 Hz clock. Use `core` or `campaign` without audio for frame timing.

```sh
python3 tools/self_review.py --tag flight_guide --suite instruments --res 1440x900
python3 tools/self_review.py --tag hull_review --suite fleet --res 1920x1080
python3 tools/self_review.py --tag ordnance --suite effects --audio
python3 tools/self_review.py --tag core_final --suite core
python3 tools/self_review.py --tag campaign_pass2 --suite campaign
python3 tools/self_review.py --tag packaged --suite campaign --app "path/to/Space Fighter 3D.app"
```

`self_review.py` verifies all screenshots in the chosen suite are non-empty
and non-black, prints `telemetry.json` (average FPS, frame time, altitude and excess above flight limits,
loaded materials `24/24`, entity counts, player pixel size, cutscene phase
check), and flags any `Failed to compile Material` errors or
`missing usage flag Nanite` warnings in `unreal.log`.

Pass `--rhi` to `tools/run_unreal.py` whenever a script compiles materials
(`MaterialEditingLibrary.recompile_material()` requires a renderer).

## Asset layout, materials & packaging

Interchange writes imported ships to `/Game/Generated/Ships/<Faction>_<Name>/SM_<Faction>_<Name>/StaticMeshes/SM_<Faction>_<Name>`,
with reduced meshes under `SourceLOD/.../StaticMeshes/..._LOD1`. The `Content/Generated/`
folder is ignored by Git.

- **`/Game/Materials/`** contains the sky, planet, combat and capital hull
  materials. `unreal/build_materials.py` embeds the code in `unreal/shaders/`
  directly into the assets. To rebuild an individual material, pass
  `--env SF_MATERIALS=space_backdrop` to the material build command.
  `unreal/apply_capital_detail.py` applies `M_CapitalHull_Master` detail
  instances to all painted ships in the published fleet. Both hull masters
  embed `HullState.ush` and sample `MPC_SectorAtmosphere` for rim color.
  Custom primitive data 4–7 controls damage, impact flash, bay or coil glow
  and warp progress. Rebuild both masters after changing that include.
- **`/Game/Materials/Hull/`** contains 16 instances of `M_FleetHull`.
  Rebuild these with `--env SF_MATERIALS=fleet_hull`. The catalog applies
  the instances to the standard finish slots defined in `fleet/model.py`.
  Ships with individual painted materials keep those assignments. The two
  Terran stations use custom primitive data at indices 0–3 for the local
  hub centre, radius, sector count and a spare component.
- **`/Game/Textures/`** contains six Webb observations, a Milky Way panorama,
  ground and weather maps for six worlds, an LRO moon, eleven hull maps
  and effect masks.
  See [source credits](../ASSETS_CREDITS.md). The importer accepts a comma-
  separated list such as `--env SF_TEXTURES=T_Sky_SolDeep,T_MilkyWay`.
- **`/Game/Audio/`** contains 99 inline 48 kHz samples. Ten loop,
  including four synchronized 32 s stereo layers on one chord progression. `MeasureThreat`
  rates nearby hostiles, recent hits and hull, and the blend of Calm, Skirmish and Armada follows on each bar.
  `Music_Boss` takes over near a flagship or fortress. `SF_AUDIO` imports a comma-separated list of cues.
  Options saves Music Volume (default 65%) to `[Audio]` in
  `Saved/Config/SpaceFighterSettings.ini`. The 24-voice world budget prioritizes
  major events and ducks background effects under cockpit cues. See the [credits](../ASSETS_CREDITS.md)
  for field recordings and CC0 libraries. Rebuilding the masters needs FFmpeg,
  NumPy and SciPy. Run `python3 tools/self_review.py --suite campaign --audio --tag mix`
  to capture the stereo output in `build/review/mix/combat.wav` and check for
  clipping or silence. The offline mixer uses a fixed 30 Hz clock. Omit
  `--audio` to measure real frame times.
- **`/Game/Audio/Voice/`** contains one 24 kHz clip per line of `CommsScript.h`. They follow
  Voice Volume and lower the music while someone speaks.
- **`/Game/Maps/MissionOne`** — default startup map (`MissionOneGameMode`).
  Stages `ASpaceEnvironment`, `AMissionOneDirector`, unbound
  `PostProcessVolume` (locked exposure + bloom + subtle vignette), orbital
  four light sources, and `PlayerStart` for all campaign missions.
- **`/Game/Maps/FlightRange`** — quick target-practice range
  (`SpaceFighterGameMode`), spawning `Terran Kestrel` at `(0, 0, 0)` facing a
  destructible `Katuri Vesper` at `(10000, 0, 0)`.
- **`/Game/Generated/FleetReview`** — true-scale showroom with all vessels in
  two faction rows, three lights, and a `PlayerStart`. Re-running
  `review_fleet.py` without `SF_REBUILD_REVIEW=1` preserves existing actor
  placements.
- **Packaging (`DefaultGame.ini` & macOS icon)** —
  `[/Script/UnrealEd.ProjectPackagingSettings]` always cooks
  `/Game/Generated/Ships`, `/Game/Materials`, `/Game/Textures`, `/Game/Audio`,
  `/Game/Maps/MissionOne`, and `/Game/Maps/FlightRange`.
  `tools/make_mac_icon.py` generates `unreal/SpaceFighter/Build/Mac/Application.icns`
  for macOS and `unreal/SpaceFighter/Build/Windows/Application.ico` for Windows
  (both tracked in Git). On Windows 11, see the [Windows build guide](windows.md)
  and run `tools\build_windows.ps1 -Published -Package` after syncing.

## 2.5D Flight & combat controls

| Input | Action |
| --- | --- |
| `Mouse` | Turn the nose and aim at the cursor in both cameras. `TurnGrip` (0.65) sets how much momentum follows the nose |
| `Mouse` up/down (chase view) | Forward flight climbs or dives toward the crosshair (`NoseClimb`). From the horizon to mid-screen counts as level |
| `A` / `D` | Slide left/right (`23500 cm/s²`) without moving the nose or crosshair. They steer when mouse aim is off |
| `X` | Half loop onto the opposite heading (`FlipDuration`, `FlipCooldown`) |
| `E` / `Q` | Hold to climb / dive (holds altitude on release; `AutoReturnToPlane=1` restores auto-return) |
| `W` / `S` | Forward thrust / retro-brake (`90 m/s` base speed cap, `28500 cm/s²` thrust) |
| `Shift` | Afterburner boost with FOV kick, chase pullback and speed dust |
| `Scroll` / `N` | Zoom in / out in `Tactical 2.5D` (`0.65×–2.20×`) / cycle radar range (`Auto / 620 m / 1.2 km / 1.6 km`) |
| `C` | Toggle camera (adjust `[Camera] TacticalLookAhead` for velocity lead in `Tactical 2.5D` `-66°` vs `Action Chase` `-10°`) |
| `Left Click` / `Space` | Fire active primary weapon (converges onto lead pip). Releasing the pulse gun above `HeatVent` vents it and charges the next `VentShots`, full heat slows it to `OverheatRate` |
| `Right Click` | Fire overcharged twin salvo |
| `F1`–`F4` / `Z` / `F` | Select or cycle weapon mode (`Pulse`, `Beam`, `Bolt`, `Rockets`) |
| `1`–`4` | Order nearby wings: attack my target, cover me, form up, fight freely |
| `Tab` / `T` / `Middle Click` | Lock the best target by line of sight and distance (ships under the cursor first). Repeat within 1.8 s for the next one |
| `[` / `]` | Cycle all hulls in FlightRange |
| `M` | Open the chooser or return to the previous screen |
| Up / Down, Page Up / Page Down, wheel, row click | Browse missions while the world is paused |
| Left / Right, selector click | Change the difficulty in the chooser |
| Enter / Launch Mission | Start the selected mission with a fresh score |
| Escape / right click | Back out of the chooser or pause sub-menus |
| `Esc` / `P` | Pause and open the in-game menu (Resume, Restart/Reset, Bindings, Options, Quit) |
| `Space` / `Enter` | Skip opening cutscene or advance on victory |
| Gamepad | Fixed layout in `Gamepad.cpp`, listed in the README. Any key or mouse movement switches back |
| `R` (on results screen) | Retry mission after Victory/Defeat (in-flight reset via `Esc` menu) |

See the [game plan](game-plan.md) for the missions and open work.
