# Improvement plan

What to improve next. Finished items are removed. Each item gives the finding, its cause and the change.

## Gameplay

### Larger features, in order of value

| Feature | Why | Time |
| --- | --- | ---: |
| G3. Breakable capital parts | Destroy turrets, engines and bays one by one. Gives large fights goals beyond one health bar. | 2 h 30 |
| G4. Gamepad with rumble | No gamepad input exists today. Needs aim assist and menu navigation. | 1 h 15 |
| G5. Ship and loadout choice | You always fly the Vesper. Offer a fast and a heavy hull, unlocked by grades. | 2 h |
| G6. Wing orders | Attack my target, cover me, regroup. Builds on `FleetCommand.cpp`. | 1 h 15 |
| G7. Upgrades between missions | Spend score on shield, cooling or salvo. Gives the 17 missions a progression. | 1 h 30 |
| G8. Enemy aces | Named pilots with a unique trail and behaviour, one every few missions. | 1 h |
| G9. Hazard sectors | Solid asteroids as cover, mines, ion storms that disable shields. | 2 h |
| G10. Endless mode | Rising waves with a score table. Reuses nearly everything. | 1 h 15 |
| G11. Weapon heat | Cannon fire builds heat, and a well-timed vent refunds it. Adds rhythm to holding the trigger. | 40 min |

G3 and G6 add the most depth. G10 gives the most replay value for the effort.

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
- Every mission has voiced radio messages with a face cam. Enemy commanders speak too. Captain
  Voss slowly turns against Admiral Kane, and her ships leave M16 and M17. Voices are generated and faces invented.
