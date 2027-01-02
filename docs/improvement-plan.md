# Improvement plan

What to improve next. Finished items are removed. Each item gives the finding, its cause and the change.

## Visuals

### V11. Shake and kill feedback ★★★ · 30 min

**Finding.** Camera shake is the same kind of offset for firing, hits and explosions.

**Change**

- Push the camera away from a blast or opposite to a salvo, then spring back.
  Reserve random shake for damage.
- Show shield hits, hull hits and kills with three distinct hit markers.
- Add a low-hull edge glow and brief HUD flicker on hull hits.
- Scale all of this with the existing camera shake option.

## Sound

The recorded battle mix measures −23.3 LUFS with a −7.4 dB peak and no clipping. Its
overall level is reasonable. The gaps are variety, depth and control.

### A1. Mix buses, limiter and volume sliders ★★★ · 35 min

**Finding.** Every sound goes straight to the output. `BattleAudio.cpp` handles volume
and ducking per voice, and the options offer only master and music volume.

**Change.** Add submixes for weapons, explosions, engines, interface and music. Put a compressor
on weapons and a limiter on the master. Duck music and engines under explosions.
Add effects and interface sliders. The engine hum and ambience then also get out of the way in big fights.

### A2. Layered weapons ★★★ · 35 min

**Finding.** The cannon fires every 0.14 s from three clips with ±3% pitch, so sustained
fire sounds like a loop. Only the cannon has three takes; the rest have two or one.

**Change**

- Build each shot from a click, a body and a low thump. Pick the layers separately,
  so that a few clips give many combinations.
- Increase the pitch range to about ±6% and add small volume changes.
- Give the salvo a short charge-up and a deep tail.
- Lower the repeated attack after the first few shots of a burst and add a firing tail on release.

### A3. Explosions with size and distance ★★★ · 20 min

**Finding.** Two cues, split at scale 1.4, cover every explosion. Distance changes only volume and
low-pass.

**Change.** Match the tiers in V7. Add a sub-bass drop for capitals, falling debris and a long
tail. Give distant blasts a muffled rumble that arrives slightly late. Add a light reverb
send: `bEnableReverbSend` is off.

### A4. Menu and cockpit sounds ★★ · 15 min

**Finding.** The pause menu, mission chooser and options play no sounds.

**Change.** Add move, confirm, back, error and mission-start sounds, plus a score count in the
debrief. Give target switching and shield recharge a more distinct sound.

### A5. Music stingers and smoother changes ★★ · 15 min

**Finding.** Three 16-second loops fade by threat level. Any large enemy on the map, or ten
enemies, selects the top layer, so large battles stay at full intensity throughout.

**Change.** Base intensity on nearby threats, recent damage and recent kills. Change on
the beat. Add short stingers for capital kills, new waves and the last enemy. Add 32- or
64-bar variations later, because 16 seconds repeats quickly.

### Later sound ideas

- **Radio chatter** *(idea)*: short, filtered lines for "missile inbound", "shields down" and wave
  arrivals, with subtitles. This would add the most character. It needs recorded or generated voices
  and your choice of style.
- Engine sounds for large ships as they pass.
- A distinct warning for rockets and lasers, panned toward the threat.
- Separate engine loops for the Vesper, Twinboom and heavy ships.

## Gameplay

### G1. Kill chains and score ★★ · 25 min

*(idea)* Kills within four seconds build a multiplier, shown beside the score with a shrinking bar
and a rising sound. Add bonuses for shooting down rockets, near misses and saving an ally. Save
the best score and grade for each mission and difficulty. A high-score table is
already listed in the [game plan](game-plan.md#open-work).

### G2. Pickup text and radar alerts ★★ · 20 min

Show floating text for pickups and bonuses. Blink new arrivals on the radar. Hide ally markers when
more than about 20 allies are in view: in M11 they cover the ships. Show the markers only for
damaged or important allies.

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
- Story missions get voiced radio messages with a futuristic face-cam overlay. Enemy
  commanders speak too. Generated voices are fine, and the faces are invented.
