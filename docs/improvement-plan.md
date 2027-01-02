# Improvement plan

What to improve next. Finished items are removed. Each item gives the finding, its cause and the change.

## Missions and story

| Item | Finding | Change |
| --- | --- | --- |
| M5. War map | Missions are a plain list. Nothing shows the way from Sirius Prime to the Crown. | A star map beside the list: the route, finished sectors and the selected one. |

## Gameplay

| Item | Finding | Change |
| --- | --- | --- |
| G2. Solid asteroids | There is no cover against fire. | Rocks at flight height that stop ships and shots. AI ships steer around them. |
| G3. Flight school | New pilots meet heat, dodges, wing orders and lasers all at once. | A short guided lesson that waits for each control to be used. |
| G4. Custom battle | Only fixed missions and waves exist. | A skirmish with a chosen size, enemy mix and sector. |

## Long-term goals

| Item | Finding | Change |
| --- | --- | --- |
| L1. Pilot record | Kills, losses and flight time are forgotten after a mission. | A saved career page with medals. |
| L2. Ship archive | The 28 ships can only be inspected outside the game. | An in-game archive that turns each model and lists its role and numbers. |

**Balance.** With a full returning fleet and the refits picked on the way, the automated pilot won 11 of 12
samples of M12 and M18 on the three harder levels. The loss was M18 on the third level. Almost all damage
to it on the hardest level came from Twinboom lasers.

## Technical foundation

### T3. Performance on the target PC ★★★ · 40 min with release checks

**Finding.** The Mac held 60 frames a second with up to 104 ships, even at native
resolution. That was a capped rate, so it does not show how much headroom is left. The
RTX 3090 has not been measured.

**Change.** Record GPU and CPU frame times for M11, M12 and M18 at 1440p and 100% scale. Then run
the unit tests, the 30 and 60 Hz `flight` checks, every review suite and the Windows package.

### Supporting work

- **Reuse projectiles and effects.** Each round and explosion spawns a new actor. Pooling
  would reduce hitches in large battles. Measure first. 50 min.

## Decisions

- Shots are crisp and clean, and each weapon keeps its own look.
- Only a dying vessel moves in slow motion, never the whole battle.
- After M18 the Crown breaks up, the survivors and Voss's ships fly home together and the grades of all missions are shown.
- The first M12 fortress, the Sovereign the Retribution and the M18 bosses fire a broadside below two-thirds hull and a shockwave below one third. Both are announced.
- Every campaign mission has a bonus goal. It raises the grade and never fails the mission.
- The pulse gun heats up. Releasing the trigger near the top vents it and charges the next 14 shots.
- Mines in M4, M9 and M13 and ion storms in M5, M11, M14 and The Long Night. Both hurt the Terrans too.
- The best grade of each mission is saved. Good grades unlock the fast Mite and the heavy Talon.
- A gamepad flies the whole game, with aim assist and rumble. Still to be tried on a real controller.
- The Long Night is an endless wave mode with refits, reinforcements and a table of the five best runs.
- Each victory offers one of three stacking refits for the pilot's ship, saved with the fleet.
- Lieutenant Rook, a Terran ace, duels you in M5, M8, M11 and M14, flees each time and falls in M18.
- Every mission has voiced radio messages with a face cam. Enemy commanders speak too. Captain
  Voss slowly turns against Admiral Kane, refuses his order in M16 and defects with her crews in M17. Voices are generated and faces invented.
