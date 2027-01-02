# Improvement plan

What to improve next, in order, with a ten-hour schedule. Visual crispness comes
first, then impact, sound and gameplay. Each item gives the finding, its cause and the change.

**How the findings were made.** The `effects` and `campaign` review suites at 1920×1080,
the same suites at native resolution for comparison, a recorded battle mix, the settings
and crash reports on the Windows PC, and a read of the code. Items marked
*(idea)* are design suggestions, not measured problems.

**Times** are rough estimates of Claude's working time, including builds and captures.
They leave out your own playtesting and listening. Impact runs from ★ to ★★★.

## The short version

1. **The game renders below the display's resolution.** At 1440p the 3D scene is drawn
   at about 1551×873 and scaled up. This softens hulls, rocks and plumes.
2. **Bolts are soft by design.** At 1080p the white core of a cannon bolt is about 1.5
   pixels wide, inside a glow about 20 pixels wide. Native resolution barely changes it, so
   the shader and shape need work.
3. **Hits and kills feel alike.** Shield and hull hits share one spark, and every explosion
   uses the same animation and lasts 1.15 s, from a rocket to a fortress.
4. **Sound has good clips but little structure.** There is no limiter, reverb or menu
   sound, and only music has its own volume.
5. **Two crash reports** on the Windows PC come from the display swap chain. Fix these first.

## Ten-hour schedule

| Block | Items | Time |
| --- | --- | ---: |
| 1. Foundation | T1 display crash and resolution, T2 projectile review suite | 1 h 15 |
| 2. Projectiles | V1 bolts, V2 colour language, V3 rockets and seekers | 1 h 45 |
| 3. Contact | V4 impacts, V5 muzzle flashes, V6 sparks | 1 h 05 |
| 4. Destruction | V7 explosion tiers, V8 capital ship deaths | 1 h 20 |
| 5. Picture | V9 bloom and contrast, V10 engine plumes | 40 min |
| 6. Feel | V11 hit-stop, shake and kill feedback | 30 min |
| 7. Sound | A1 buses, A2 weapon layers, A3 explosions, A4 menu sounds, A5 music stingers | 2 h |
| 8. Gameplay | G1 kill chains, G2 pickup text and radar alerts | 45 min |
| 9. Release | T3 Windows performance, full checks, package | 40 min |
| | **Total** | **10 h** |

If time runs short, drop block 8 first, then A5 and V8. Blocks 1 to 3 give the largest
visible gain. Make one commit per item so that any single change can be reverted.

## Visuals

### V1. Redraw the bolts with a hard core ★★★ · 50 min

**Finding.** `Projectile.ush` builds each bolt from several wide Gaussian glows. The cannon
core (`exp2(-dist*dist*195)`) is about 1.5 pixels wide at the default tactical zoom and
narrows along the tail. `Flare.ush` then puts a broad glow over the head. The result is a
coloured smear with no edge. Ion and salvo rounds have the same problem at a larger size.

**Change**

- Give every bolt three clear zones: a near-white core with an antialiased edge (`fwidth`,
  as `Hull.ush` already does), a thin saturated rim, and a faint short glow.
- Set a minimum core width of 2.5 to 3 screen pixels in `FBattleVisuals::DrawShot`.
  Today the minimum applies to the whole ribbon, not the core.
- Use a pointed head and a tapered tail. Shorten the cannon tail from 1990 to about 1200 cm.
- Shrink the head flare by about 40% and remove the horizontal streak from ordinary rounds.
  Keep it for salvos and twin lasers so that it signals power.
- Give each weapon its own outline: needle (cannon), long thin lance (beam), fat diamond
  (ion), twin helix (salvo).

**Files.** `unreal/shaders/Projectile.ush`, `Flare.ush`, `BattleVFX.cpp` (`Profile`, `DrawShot`).

**Check.** In a 4× crop at tactical zoom, the core has a visible edge and the four pilot
weapons can be told apart in greyscale.

### V2. One colour language for shots ★★★ · 20 min

**Finding.** Colour does not say who fired. Terran capital shots and rockets are red, but
so are the seekers of your own Mite and Sickle allies (`ClassifyMount` in `AIShip.cpp`). Red
and orange shots also fade into the red skies of M11 and M17.

**Change**

- Keep hostile fire in red to amber and friendly fire in cyan to violet.
- Mark what threatens *you*: a brighter core and slow pulse on rounds that track the pilot.
- Draw allied fire about 30% dimmer, so your own shots and threats stand out in fleet battles.
- Add a thin dark outline behind hostile rounds. Additive light alone cannot stand out on
  a bright nebula. This needs a small translucent batch under `Ribbons`.
- Add a colour-blind palette option *(idea)*.

### V3. Cleaner rockets and seekers ★★ · 35 min

**Finding.** Rocket smoke is a wide, pinkish-white band with blurred edges. It hides the
modelled rocket, and close pairs merge into one cloud. Seeker tails read well already.

**Change.** Use a small, bright motor flame, then a thin trail that breaks into separate puffs
and cools from orange to dark grey. Halve the trail width and fade it sooner. Add a small
blinking light to hostile rockets. Leave the seeker helix, but sharpen its two strands.

### V4. Impacts that show what was hit ★★★ · 35 min

**Finding.** `AFighterProjectile::HandleHit` always spawns the same spark in the colour of the
shot. The shield bubble is a full sphere, which covers small ships and shows its polygon edge.

**Change**

- **Shield hit:** a small hexagon patch at the contact point with a ripple, no metal sparks.
  Reserve the full bubble for the moment the shield breaks.
- **Hull hit:** white-hot sparks thrown along the surface normal, a short flash and a
  glowing scorch that cools for a second.
- **Shield break:** shards fly outward and the bubble collapses in about 0.25 s.
- Fit the bubble to the hull's length, width and height, and use a smoother sphere.
- Scale the effect by damage so that a salvo hit is clearly larger than a cannon hit.

**Files.** `FighterProjectile.cpp`, `SpaceEffectActor.cpp`, `BattleVFX.cpp`, `Shield.ush`.

### V5. Sharper muzzle flashes ★★ · 15 min

Draw a two-frame star with hard spokes, then a quick fade, in place of the soft round
flare. Vary its roll and size for each shot. Add a small recoil to the firing mount on
capital ships *(idea)*.

### V6. Sparks that look like sparks ★★ · 15 min

**Finding.** In the detonation capture, sparks are straight bars with blunt ends. Style 5 in
`Flare.ush` fades along the streak but does not narrow it.

**Change.** Taper both ends, shift the colour from white through yellow to red with age, and
mix many thin sparks with a few large ones. Let some flicker out early.

### V7. Explosion tiers ★★★ · 45 min

**Finding.** `SpawnExplosion` uses one 64-frame atlas and a fixed 1.15 s. Only size and
rotation change. Two thick orange rings dominate the image, and the last frames are
a dull, nearly opaque smoke ball that hides the fight.

**Change**

| Tier | Used for | Look | Length |
| --- | --- | --- | ---: |
| Small | rockets, shot-down missiles | white pop, sparks, no ring | 0.35 s |
| Fighter | ships under 30 m | flash, fireball, hull fragments, thin ring | 0.9 s |
| Heavy | frigates and destroyers | two or three blasts, hot fragments with trails | 1.8 s |
| Capital | carriers and stations | see V8 | 3 to 4 s |

- Start each explosion with a one-frame white core so that it has a clear hit moment.
- Replace the two thick rings with one thin ring of 2 to 3 pixels.
- Make the smoke thinner, and fade it by 70% of the effect.
- Alternate two or three atlases so that neighbouring kills differ.

### V8. Capital ship deaths ★★★ · 35 min

**Finding.** `AAIShip::TickWreck` tilts the hull for up to 2.3 s, sets off small blasts, then
makes the whole mesh disappear in one explosion.

**Change.** Build up in steps: lights flicker out, fires run from bow to stern, light breaks
through the hull seams, then a flash and a wide ring. Split the hull along a moving cut
plane in the hull material, so that two halves drift apart and burn out. This needs no new ship models.

### V9. Bloom and contrast ★★ · 20 min

**Finding.** Bloom is 0.68 to 0.82 depending on the sector, with a threshold of 1.08, and the
bolt shaders add their own glow on top. The sky is full of bright stars that compete
with small shots.

**Change**

- Lower bloom to about 0.45 and raise the threshold, so only cores and engines glow.
- Dim the stars and nebula by about 15 to 20% behind the battle plane.
- Add mild sharpening with `r.Tonemapper.Sharpen` at about 0.3 to 0.5. Compare before keeping it.
- Strengthen the rim light a little so that dark hulls separate from dark sky.

### V10. Stable engine plumes ★★ · 20 min

**Finding.** At tactical zoom, distant plumes break up into speckles. The turbulence becomes
finer than a pixel, and additive effects opt out of most temporal smoothing
(`enable_responsive_aa` in `build_materials.py`).

**Change.** Fade the noise and shock diamonds as they approach pixel size, using `fwidth` in
`Thruster.ush`. Distant ships then get a clean, solid flame. Test responsive AA on and off.

### V11. Hit-stop, shake and kill feedback ★★★ · 30 min

**Finding.** Slow motion exists only for salvo kills on ships over 45 m: 0.06 s at 82%
speed, which is hard to notice. Camera shake is the same kind of offset for firing, hits and explosions.

**Change**

- Heavy kill: 0.08 s at 30% speed. Capital kill: 0.5 s at 40%. Cap how often it happens.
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

### T1. Display crash, resolution and quality options ★★★ · 45 min

**Findings**

- Both crash reports on the Windows PC show `DXGI_ERROR_NOT_CURRENTLY_AVAILABLE` in
  `WindowsD3D12Viewport.cpp`. This usually points to switching in or out of exclusive
  fullscreen. The cause is not yet confirmed.
- Nothing sets a screen percentage, so Unreal picks one from the display size:

  | Output | 3D scene | Share |
  | --- | --- | ---: |
  | 1600×900 | 1335×751 | 83% |
  | 1920×1080 | 1399×787 | 73% |
  | 2560×1440 | 1551×873 | 61% |
  | 3840×2160 | 1920×1080 | 50% |

- The saved settings on that PC ask for 1600×900 on a 2560×1440 display. The options menu has no
  resolution setting to correct it. Check what borderless mode really outputs there.

**Change**

- Reproduce the crash by switching modes and using Alt+Tab. Consider removing exclusive fullscreen and
  keeping borderless and windowed.
- Use the desktop resolution on first launch and in borderless mode.
- Add **Resolution**, **Render scale** (67, 80, 100%) and **Quality** options. Default
  to 100% if T3 confirms the speed.

**Files.** `GameMenu.cpp`, `Config/DefaultEngine.ini`.

### T2. Projectile review suite ★★ · 30 min

**Finding.** The `effects` suite shows weapons close up, where they look best. The softness
appears at the tactical zoom used in play.

**Change.** Add a `projectiles` suite to `self_review.py`. Fire each weapon at tactical, wide and
chase zoom over a dark and a bright sky, and save 4× crops. Measure core width and edge contrast,
so that V1 to V6 have a before and after.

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

## Decisions for you

1. **Style.** Should shots be clean and sharp like an arcade game, or realistic tracers? This plan
   assumes clean and sharp, because it reads best from the tactical camera.
2. **Slow motion.** V11 briefly slows the whole battle on large kills. Some players dislike this, so it
   could be an option.
3. **Voices.** Do you want radio chatter, and may it use generated voices?
4. **After these ten hours.** G3 breakable capital parts is the recommended next milestone.
