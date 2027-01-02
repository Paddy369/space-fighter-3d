# Improvement plan

What to improve next. Finished items are removed. Each item gives the finding, its cause and the change.

## Gameplay

### Larger features, in order of value

| Feature | Why | Time |
| --- | --- | ---: |
| G9. Solid asteroids | Cover against fire. The AI needs to steer around them first. | 2 h |
| G11. Weapon heat | Cannon fire builds heat, and a well-timed vent refunds it. Adds rhythm to holding the trigger. | 40 min |



**Balance still to settle.** With the final difficulty values, the automated pilot lost M17 in both
Hard runs and both Nightmare runs, and won M12 on Nightmare in one run of two. It is a weaker player
than a person, so play M17 yourself before changing the numbers.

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
- **Saved-game safety.** Keep a backup of the campaign save and recover from a damaged file. 20 min.
- **Accessibility.** Text size, reduced flashes, hold or toggle for boost. 35 min.

## Decisions

- Shots are crisp and clean, and each weapon keeps its own look.
- Only a dying vessel moves in slow motion, never the whole battle.
- Mines in M4, M9 and M13 and ion storms in M5, M11, M14 and The Long Night. Both hurt the Terrans too.
- The best grade of each mission is saved. Good grades unlock the fast Mite and the heavy Talon.
- A gamepad flies the whole game, with aim assist and rumble. Still to be tried on a real controller.
- The Long Night is an endless wave mode with refits, reinforcements and a table of the five best runs.
- Each victory offers one of three stacking refits for the pilot's ship, saved with the fleet.
- Lieutenant Rook, a Terran ace, duels you in M5, M8, M11 and M14, flees each time and falls in M17.
- Every mission has voiced radio messages with a face cam. Enemy commanders speak too. Captain
  Voss slowly turns against Admiral Kane, and her ships leave M16 and M17. Voices are generated and faces invented.
