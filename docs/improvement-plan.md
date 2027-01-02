# Improvement plan

What to improve next. Finished items are removed. Each item gives the finding, its cause and the change.

## Missions and story

| Item | Finding | Change |
| --- | --- | --- |
| M1. Bonus goals | Only M13–M17 have them, so the first twelve missions play the same way each time. | One optional goal for each of M1–M12, tied to what makes that mission special. It counts for the grade. |
| M2. Ending | M17 closes with one line of text. | An epilogue: the Crown breaks up, the surviving fleet jumps home and Veyra, Tiko and Voss speak a last time. Then credits with the pilot's grades. |
| M3. Victory shots | Each victory shows the same overhead orbit. | A short flight along the surviving fleet, picked from several camera moves. |
| M4. Voss's choice | Captain Voss turns against Kane only over the radio. | A new mission between M15 and M16: cover her defecting ships on their way out. |

## Gameplay

| Item | Finding | Change |
| --- | --- | --- |
| G1. Flagship phases | The Sovereign and the Crown Fortress fight the same way at every health level. | New attacks at set health levels, each with a clear warning. |
| G2. Solid asteroids | There is no cover against fire. | Rocks that stop shots. The AI needs to steer around them first. |

## Sound

| Item | Finding | Change |
| --- | --- | --- |
| S1. Hazard sounds | Mines and ion storms borrow the rocket warning and the shield break. | A mine beep that speeds up, a mine blast, thunder and a storm hum. |
| S2. Distant battle | A large battle is silent away from the pilot. | A low rumble layer that follows the number of ships fighting nearby. |

**Balance.** With a full returning fleet and the refits picked on the way, the automated pilot won 11 of 12
samples of M12 and M17 on the three harder levels. The loss was M17 on the third level. Almost all damage
to it on the hardest level came from Twinboom lasers.

## Technical foundation

### T3. Performance on the target PC ★★★ · 40 min with release checks

**Finding.** The Mac held 60 frames a second with up to 104 ships, even at native
resolution. That was a capped rate, so it does not show how much headroom is left. The
RTX 3090 has not been measured.

**Change.** Record GPU and CPU frame times for M11, M12 and M17 at 1440p and 100% scale. Then run
the unit tests, the 30 and 60 Hz `flight` checks, every review suite and the Windows package.

### Supporting work

- **Reuse projectiles and effects.** Each round and explosion spawns a new actor. Pooling
  would reduce hitches in large battles. Measure first. 50 min.

## Decisions

- Shots are crisp and clean, and each weapon keeps its own look.
- Only a dying vessel moves in slow motion, never the whole battle.
- The pulse gun heats up. Releasing the trigger near the top vents it and charges the next 14 shots.
- Mines in M4, M9 and M13 and ion storms in M5, M11, M14 and The Long Night. Both hurt the Terrans too.
- The best grade of each mission is saved. Good grades unlock the fast Mite and the heavy Talon.
- A gamepad flies the whole game, with aim assist and rumble. Still to be tried on a real controller.
- The Long Night is an endless wave mode with refits, reinforcements and a table of the five best runs.
- Each victory offers one of three stacking refits for the pilot's ship, saved with the fleet.
- Lieutenant Rook, a Terran ace, duels you in M5, M8, M11 and M14, flees each time and falls in M17.
- Every mission has voiced radio messages with a face cam. Enemy commanders speak too. Captain
  Voss slowly turns against Admiral Kane, and her ships leave M16 and M17. Voices are generated and faces invented.
