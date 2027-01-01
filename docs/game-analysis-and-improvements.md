# Space Fighter 3D — Deep Technical & Gameplay Audit and Improvement Plan

**Scope:** Independent code, config, shader, audio/VFX, and campaign audit of the UE 5.9 C++ runtime (`unreal/SpaceFighter/Source/SpaceFighter/`), `SpaceFighterConfig.ini`, shaders (`unreal/shaders/`), automated review/test harnesses (`tools/`, `tests/`), and project documentation (`README.md`, `docs/`).  
**Codebase baseline:** ~12,500 lines of C++ across 35 source/header files, 28 ships, 12 campaign missions, 21 materials/shaders, 41 audio cues, and 28 Python unit tests.

---

## 1. Executive Summary & Overall Assessment

Space Fighter 3D is an impressively cohesive solo/small-team UE 5.9 vertical-slice-to-campaign implementation. Rather than leaning on bloated Blueprint graphs or heavy third-party plugins, the project achieves a tight, readable, high-craft arcade space combat loop in pure C++ with custom HLSL shaders and a remarkably disciplined asset and verification pipeline.

### Core Strengths
1. **Clean, high-performance batched VFX architecture (`BattleVFX.cpp`, `unreal/shaders/`):** Rendering all projectile ribbons, 3D rolling missiles, engine plumes, afterburner wakes, muzzle jets, and sparks through four dynamically updated `UProceduralMeshComponent` batches (`Ribbons`, `Flares`, `Jets`, `Missiles`) gives crisp visual readability across both cameras in ~4 draw calls. The HLSL shaders (`Hull.ush` with radial station paneling and anti-aliased deck windows, `Projectile.ush` with 9 distinct styles, `Shield.ush` triplanar hex ripples, `Explosion.ush` 64-frame ray-marched volume atlas) punch well above typical indie quality.
2. **Faithful, tactile arcade combat core (`FlightCombat.h/.cpp`, `FighterProjectile.cpp`):** Continuous 3D swept projectile-vs-projectile interception (`FlightCombat::SegmentsCross`), RS2-calibrated weapon grades (straight pulses, pink boomerang seekers, curved guided rockets, capital turrets, Twinboom 4-second sweeping lasers), and frame-rate-invariant integration (`Alpha = 1 - 0.8^(Dt * 25)`) make the underlying gunplay genuinely engaging.
3. **Custom typography & batched Canvas HUD (`FlightDisplay.h`, `SpaceFighterHUD.cpp`):** Single-pass `FCanvasTriangleItem` batching with bundled `Chakra Petch` and `Barlow Semi Condensed` fonts looks sharp, cohesive, and scalable across aspect ratios.
4. **Best-in-class automated QA discipline (`FlightCheck.cpp`, `EffectsReview.cpp`, `tools/self_review.py`, `tests/`):** Running headless 30/60 Hz full-campaign simulations plus five automated screenshot/telemetry suites and 28 Python mesh/audio/shader contract tests is rare and gives huge confidence for future refactors.
5. **Runtime tunability (`GameConfig.h/.cpp`, `SpaceFighterConfig.ini`):** Externalizing flight dynamics, elevation, AI multipliers, scaling, and per-ship overrides into a hot-reloadable INI next to `SpaceFighter.exe` is an outstanding developer and player ergonomics feature.

### Highest-Leverage Gaps
1. **Severe O(N²) & dynamic-light scalability cliffs in M11–M12 (50–90+ ships):** `AAIShip::Tick()` executes **three separate `TActorIterator<AAIShip>` scans per ship per tick** (up to ~19,200 iterator steps/tick at 80 ships), `AFighterProjectile::Tick()` executes **O(P_player × P_all)** `TActorIterator<AFighterProjectile>` scans per tick, and heavy bolts/ripples/explosions spawn dozens to hundreds of unpooled `UPointLightComponent`s and `UMaterialInstanceDynamic`s simultaneously.
2. **Real gameplay & feel bugs hiding in plain sight:**
   - **Flight physics inversion:** With `ThrustAcceleration = 15200` and `PassiveDrag = 2.4`, forward terminal velocity is `6,333 cm/s` (never reaching `MaxSpeed = 7200`), while lateral strafe (`21600 / 2.4 = 9000 -> clamped to 7200`) is **14% faster sideways than forward**.
   - **Lead reticle inaccuracy for special weapons:** `AFighterPawn::ComputeLeadPoint()` always uses base `ProjectileSpeed` (`24,000 cm/s`) even in `Beam` (`31,680`), `Bolt` (`31,680`), and `Rockets` (`27,600`) modes—causing a **15–32% lead error**.
   - **Broken Action Chase aiming:** Mouse steering is disabled in `ActionChase`, and the aiming reticle is hardcoded to `(W/2, H/2)` despite the `-19°` to `-27°` camera pitch and `+700 cm` Z offset—creating severe bore-sight parallax.
   - **Broken FlightRange target collision for half the fleet:** `ATargetShip` uses `KaturiHull`, so switching to any of the **13 Katuri vessels** in FlightRange makes shots pass straight through the target dummy.
   - **Dead `bClearToJump` flag & dormant carriers in M11–M12:** `AAIShip::bClearToJump` is never set `true` (dragging M2's 1.25 km escort to ~100 seconds), and carrier launches are gated by `FactionAlive < 14`, rendering all Chrysalis/Calyx/Haven carriers completely dormant throughout M11–M12.
   - **Silently clamped projectile speed & powerup teleportation:** `UProjectileMovementComponent::MaxSpeed` is hardcoded to `32,000` (clamping INI overrides), `ASpacePowerup` clamps coordinates to `±52,000 cm` (teleporting M6–M12 drops hundreds of meters), and powerups at `Z = 0` cannot be collected while climbing/diving (`|Z| > 18.5 m`).
   - **Ammo persistence & kill-credit inflation:** Special weapon ammo never resets between missions/restarts; `NotifyShipDestroyed()` credits AI ally kills to player `Kills` and `Score`; `SFX_AmbientSpace` ignores `MasterVolume`.
3. **Situational awareness gaps in crowded 2.5D+Z battles:** Non-locked ships show no health bars, enemies/allies lack 3D elevation stems or `ΔZ` readouts (critical when dodging Twinbooms with R/F), the `620 m` radar overflows in `1,200+ m` battles without distinguishing fighters from capitals/carriers, and `Incoming()` only warns about a single tracking missile at a time.
4. **Architectural debt in `MissionOneDirector.cpp` (3,637 lines):** Four distinct responsibilities (campaign mission logic, automated self-review storyboards, fleet checkpoint persistence, and mission menu input) are tightly coupled into one giant actor class spread across four `.cpp` files.

---

## 2. Prioritized Improvement Matrix

| Priority | ID | Area | Issue / Opportunity | Impact | Effort | Primary Files |
|---|---|---|---|---|---|---|
| **P0** | **P0-1** | Perf / Scale | Replace O(N²) `TActorIterator` loops in `AIShip`, `FighterProjectile`, `FighterPawn`, and HUD with a `UCombatRegistrySubsystem` + 2D spatial hash grid | **Massive** (M11–M12 frame time) | Medium (2–3d) | `AIShip.cpp`, `FighterProjectile.cpp`, `FlightContacts.cpp`, `FlightInstruments.cpp` |
| **P0** | **P0-2** | Perf / VFX | Pool `ASpaceEffectActor`, cache materials, coalesce per-ship `ShieldRipple`, and enforce a dynamic `UPointLightComponent` budget | **High** (eliminates M11–M12 hitches/GC) | Medium (1–2d) | `SpaceEffectActor.cpp`, `FighterProjectile.cpp` |
| **P0** | **P0-3** | Combat Bug | Fix `ATargetShip` faction collision (all 13 Katuri ships pass through target in FlightRange) & make `TwinBeam` target the shooter's opposing faction | **High** (fixes FlightRange & Twinboom) | Tiny (<2h) | `TargetShip.cpp`, `FighterProjectile.cpp` |
| **P0** | **P0-4** | Combat Bug | Fix `UProjectileMovementComponent::MaxSpeed` silent clamp (`32000`), powerup `Bound = 52000` teleportation, 2D pickup cylinder for R/F altitude, and weapon ammo reset on mission start/restart | **High** (config & campaign integrity) | Small (0.5d) | `FighterProjectile.cpp`, `SpacePowerup.cpp`, `FighterPawn.cpp`, `MissionOneDirector.cpp` |
| **P0** | **P0-5** | AI / Balance | Fix dormant carriers in M11–M12 (`FactionAlive < 14`), wire up dead `bClearToJump` in M2, fix `Wasp` 1,600 AOE capital-oneshot splash, and fix `SetCutsceneControl(false)` `QueryOnly` downgrade | **High** (core mission balance) | Small (0.5d) | `AIShip.cpp`, `MissionOneDirector.cpp`, `FighterPawn.cpp` |
| **P0** | **P0-6** | Audio / UI Bug | Make `SFX_AmbientSpace` respect `MasterVolume`, fix `Options` Camera Mode toggle desync after pressing `C`, and add Options/Quit buttons to the opening Mission Menu | **High** (basic shipping polish) | Small (0.5d) | `SpaceEnvironment.cpp`, `GameMenu.cpp`, `MissionMenu.h/.cpp`, `SpaceFighterHUD.cpp` |
| **P1** | **P1-1** | Flight Feel | Rebalance `ThrustAcceleration` vs `PassiveDrag` (`MaxSpeed` actually reachable forward, forward >= strafe) and fix `ComputeLeadPoint()` to use active weapon's actual projectile speed | **High** (every second of play) | Small (0.5d) | `FighterPawn.cpp`, `SpaceFighterConfig.ini` |
| **P1** | **P1-2** | Camera / Aim | Project true bore-sight reticle in `ActionChase` + add optional mouse yaw steering in `ActionChase` | **High** (makes Action Chase truly playable) | Small (1d) | `FighterPawn.cpp`, `FlightContacts.cpp` |
| **P1** | **P1-3** | HUD / UX | Add compact health bars on damaged/objective ships, enemy/ally 3D elevation stems + `ΔZ` readout on `TargetLock`, and multi-threat `Incoming()` arrows | **High** (readability in 3D + big battles) | Medium (1–2d) | `FlightContacts.cpp`, `FlightDisplay.h` |
| **P1** | **P1-4** | HUD / Radar | Dynamic/toggleable radar zoom (`620 m` / `1,250 m`), distinct icons for carriers/capitals vs fighters, and elevation ticks on radar contacts | **High** (essential for M2, M6–M12) | Small (1d) | `FlightInstruments.cpp`, `FighterPawn.cpp` |
| **P1** | **P1-5** | Campaign | Fix kill-credit (`bLastHitByPlayer` with damage-attribution window), cap/compact `DeployVeterans()` rank depth in M11–M12, fix `InitialAllies` tracking, and add mission debrief summary | **High** (campaign clarity & pacing) | Medium (1–2d) | `MissionOneDirector.cpp`, `AIShip.cpp`, `SpaceFighterHUD.cpp` |
| **P1** | **P1-6** | Perf / Env | Convert `SpaceDebris.cpp` from 100 individual `UProceduralMeshComponent`s to 1–4 `UInstancedStaticMeshComponent` asteroid archetypes | **Medium-High** (-96 draw calls/frame) | Small (1d) | `SpaceDebris.cpp`, `SpaceEnvironment.h` |
| **P2** | **P2-1** | AI Tactics | Add target hysteresis + threat-ratio scoring (`HP/DPS × range × priority`), role-specific combat behavior (bombers, escorts, broadsides), and live AI engine throttle/strafe calls to `UBattleVFX::Throttle` | **High** (smarter, livelier battles) | Medium (2–3d) | `AIShip.cpp`, `BattleVFX.cpp` |
| **P2** | **P2-2** | Audio / Music | Add dynamic adaptive soundtrack (ambient / combat / capital-clash / victory stingers) and continuous distance attenuation on 4-second `TwinLaser` beams | **High** (emotional weight) | Medium (2–3d) | `BattleAudio.h/.cpp`, `tools/master_audio.py` |
| **P2** | **P2-3** | Config / UX | Unify `[Player]` vs `[Ship.vesper]`, log warnings on unknown INI keys, add in-game "Reload Config" button + active INI path display, allow double-click mission launch & secondary key rebinds | **Medium** (modding & UX polish) | Small (1d) | `GameConfig.cpp`, `GameMenu.cpp`, `MissionMenu.cpp`, `SpaceFighterHUD.cpp` |
| **P2** | **P2-4** | Architecture | Decompose 3,637-line `MissionOneDirector.cpp` into data-driven `FMissionDefinition` assets/tables + separate `USelfReviewSubsystem` + `UFleetRosterSubsystem` | **High** (long-term velocity) | Large (3–5d) | `MissionOneDirector.h/.cpp`, `FlightCheck.cpp`, `EffectsReview.cpp` |
| **P2** | **P2-5** | QA / Docs | Extend `self_review.py` `campaign` suite to M11–M12 (with frame-time budgets), add FlightRange + Config + GameMenu checks to `FlightCheck`, and fix doc drift (`V/B` -> `R/F`, M1–M12) | **Medium** (prevents regressions) | Small (1d) | `tools/self_review.py`, `FlightCheck.cpp`, `docs/game-plan.md` |
| **P3** | **P3-1** | RS2 Parity | Implement independent per-mount AI weapon timers (`C7`), destructible station launchers/bays (`C11`), exact carrier quotas, and reclaimable fighters | **High** (tactical depth on capitals) | Large (4–6d) | `AIShip.h/.cpp`, `ShipCatalog.h/.cpp` |
| **P3** | **P3-2** | Replayability | Four difficulty tiers (`M4`), persistent high-score table & mission star/medal ranks (`M5`), endless Skirmish / Custom Fleet Battle generator | **High** (longevity) | Large (4–6d) | `MissionOneDirector.cpp`, `GameMenu.h/.cpp`, `SpaceFighterHUD.cpp` |
| **P3** | **P3-3** | Hazards / Env | Interactive destructible planets (`M1`), collidable/shatterable meteor hazards (`M2`), and unique celestial landmarks for M11 (Proxima Rift) & M12 (Apocalypse Outpost) | **Medium-High** (spectacle & variety) | Large (4–5d) | `SpaceEnvironment.cpp`, `SpaceDebris.cpp`, `AIShip.cpp` |
| **P3** | **P3-4** | Controls | Full Gamepad / Twin-Stick controller support (left stick thrust/strafe, right stick aim, triggers fire/salvo, bumpers climb/dive) | **Medium-High** (accessibility & audience) | Medium (2–3d) | `FighterPawn.cpp`, `GameMenu.h/.cpp`, `MissionMenu.cpp` |

---

## 3. Deep-Dive Analysis

### 3.1 Core Flight Feel, Camera & Controls

**Files inspected:** `FighterPawn.h/.cpp`, `FlightCombat.h/.cpp`, `GameMenu.h/.cpp`, `DefaultInput.ini`, `SpaceFighterConfig.ini`.

#### Findings & Concrete Measurements
1. **Forward Thrust Cannot Reach `MaxSpeed`, While Pure Strafing Is Faster Than Flying Forward (`FighterPawn.cpp:950–966`, `SpaceFighterConfig.ini:16–22`):**
   - Flight integration applies `Velocity += Accel * Dt`, then `Velocity *= FMath::Exp(-PassiveDrag * Dt)`, then clamps to `SpeedCap = MaxSpeed * BoostFactor`.
   - Solving steady-state terminal speed $V_{\text{term}} = a / d$ with current defaults (`PassiveDrag = 2.4`, `MaxSpeed = 7200`, `BoostMultiplier = 1.60`, `SpeedCap = 11520`):
     - **Forward (`W` only):** $15200 / 2.4 = \mathbf{6,333\text{ cm/s}}$ (**12% below `MaxSpeed = 7200`**!).
     - **Pure lateral strafe (`Q` or `E` only):** $21600 / 2.4 = 9,000 \rightarrow$ clamped to $\mathbf{7,200\text{ cm/s}}$ (**14% faster sideways than flying straight forward!**).
     - **Boost forward (`Shift`):** $(15200 \times 1.6) / 2.4 = \mathbf{10,133\text{ cm/s}}$ (**12% below `SpeedCap = 11,520`**!).
     - **Diagonal `W + Q/E`:** $\sqrt{15200^2 + 21600^2} / 2.4 = 11,004 \rightarrow$ clamped to `7200`, so flying diagonally is noticeably snappier and faster than flying straight ahead.
   - **Fix:** Raise `ThrustAcceleration` to `~20500–22500` (so forward terminal speed reaches `7200` crisply and boost hits `11520`), or reduce `PassiveDrag` to `~1.9–2.0` while keeping `BrakeDrag = 7.0`, and ensure `StrafeAcceleration <= ThrustAcceleration` (or apply an elliptical speed envelope where lateral cap is `0.85–0.90 × MaxSpeed`) so the ship feels like a high-thrust starfighter rather than a sideways crab.

2. **Lead Reticle & Auto-Aim Lead Are Wrong by 15–32% on Beam, Bolt, and Rockets (`FighterPawn.cpp:544–551`, `666–698`):**
   - `AFighterPawn::ComputeLeadPoint()` always passes base `ProjectileSpeed` (`24,000 cm/s`) to `FlightCombat::Intercept()`.
   - Yet `AFighterPawn::FirePrimary()` fires `Beam` and `Bolt` at `ProjectileSpeed * 1.32f` (`31,680 cm/s`) and `Rockets` at `ProjectileSpeed * 1.15f` (`27,600 cm/s`).
   - Result: Whenever the player uses any pickup weapon, the gold HUD lead ring and Action Chase lock cone lead *too far ahead*, actively steering shots off-target against fast fighters!
   - **Fix:** Extract a helper `AFighterPawn::GetActiveProjectileSpeed()` shared by both `FirePrimary()` and `ComputeLeadPoint()`.

3. **`ActionChase` Camera Is Second-Class: No Mouse Steering + Broken Reticle Parallax (`FighterPawn.cpp:889–929`, `FlightContacts.cpp:102`):**
   - In `FighterPawn.cpp:889`, mouse input is strictly gated by `CameraStyle == ECameraStyle::Tactical25D`. Switching to `ActionChase` (`C`) leaves the mouse completely dead for steering—forcing A/D keyboard-only turning.
   - Worse, in `ActionChase`, `CameraBoom` sits at `-19°` to `-27°` pitch with `SocketOffset.Z = +700 cm`, so the ship's forward weapon bore-sight projects well *below* viewport center. Yet `FlightContacts.cpp:102` draws the crosshair at `(D.W * 0.5f, D.H * 0.5f)`, causing shots to land noticeably below the crosshair whenever no target is inside the `12°` lock cone.
   - **Fix:**
     - Project the actual convergence point (`GetActorLocation() + GetAimDirection() * 18000.f`) to screen space for the `ActionChase` reticle.
     - Add optional mouse-offset / mouse-delta yaw steering in `ActionChase` (respecting `IsMouseAimEnabled()`), with a soft deadzone around center so players can dogfight smoothly in chase view.

4. **Collision Mode Downgrade After Every Cutscene (`FighterPawn.cpp:183` vs `:245`) & Constructor Bug (`:56–57`):**
   - `ResetFlightState()` sets `HullMesh->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics)`.
   - `SetCutsceneControl(false)` (called at the end of every mission intro via `FinishIntroIntoCombat()`) sets `HullMesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly)`. While swept movement queries still work, this creates inconsistent collision state between `FlightRange`, `SkipIntro()`, and post-cutscene play.
   - `AFighterPawn::AFighterPawn()` has a dead duplicate line: `CameraBoom->CameraLagSpeed = 24.f; CameraBoom->CameraLagSpeed = 6.5f;` (lines 56–57).

5. **Vertical Evasion (`R`/`F`) Interaction With Powerups & Aiming (`FlightCombat.h:20–29`, `SpacePowerup.cpp:133`):**
   - `FlightCombat::NextAltitude()` is mathematically clean and well-tested (`±3600 cm`, `6600 cm/s` cap, `exp(-6*Dt)` climb / `exp(-2.15*Dt)` return).
   - However, because `ASpacePowerup` stays at `Z = 0` and checks 3D `FVector::Dist(Loc, Player->GetActorLocation()) <= 1850.f`, a pilot flying directly over a powerup while climbing (`Z = +2000..+3600 cm`) or diving (`Z = -2000..-3600 cm`) fails to collect it.
   - **Fix:** Use a cylindrical pickup check (`Dist2D <= 1850.f && FMath::Abs(DeltaZ) <= 4000.f`) or gently magnetize nearby powerups toward the player's 3D position within `3,200 cm`!

6. **Pause / Options / Keybinding UX Rough Edges (`GameMenu.h/.cpp`, `MissionMenu.cpp`):**
   - **Camera Mode Option Desync (`GameMenu.cpp:443–456, 551–564`):** `GetOptionValueText(1)` displays `Pawn->GetCameraStyle()`, but `AdjustOption(1)` flips `bDefaultChaseCamera` rather than `!bCurrentlyChase`. Pressing `C` in flight then clicking `CAMERA MODE` in Options requires **two clicks** to change mode!
   - **No Options or Quit on the Opening Screen (`MissionMenu.cpp:53–57`):** When `bOpeningMenu == true`, pressing `Esc` is ignored and there is no Options or Quit button. Players must launch Mission 1 first just to adjust volume, fullscreen, or exit the game.
   - **Incomplete Rebinding:** Only `PrimaryKeys` can be rebound (`GameMenu.cpp:259`), `F1–F4` weapon hotkeys are hardcoded in `FighterPawn.cpp:855–858` and absent from `EFlightAction` and `BindableKeyPool()`, and clicking a secondary-bound key silently wipes it with no UI to assign secondary keys.
   - **No Gamepad Support:** `DefaultInput.ini` defines gamepad axis curves, but `FighterPawn.cpp` and `GameMenu.cpp` poll zero gamepad keys/axes.

---

### 3.2 Combat Mechanics, Weapons & Balance

**Files inspected:** `FighterProjectile.h/.cpp`, `ShipCatalog.h/.cpp`, `SpacePowerup.h/.cpp`, `GameConfig.h/.cpp`, `SpaceFighterConfig.ini`, `TargetShip.cpp`.

#### Findings & Concrete Measurements
1. **Hardcoded `Movement->MaxSpeed = 32000.f` Silently Clamps Config & Fast Weapons (`FighterProjectile.cpp:42`):**
   - `GameConfig.cpp:113` permits `ProjectileSpeed` up to `80000.f`, and default `Beam`/`Bolt` already travel at `24000 × 1.32 = 31,680 cm/s` (just 1% under the cap).
   - Raising `ProjectileSpeed` above `24,242` in `SpaceFighterConfig.ini` causes `Beam`/`Bolt` (and above `32,000`, all player weapons) to be silently clamped to `32,000 cm/s` by `UProjectileMovementComponent`.
   - **Fix:** In `AFighterProjectile::InitProjectile()`, set `Movement->MaxSpeed = FMath::Max(32000.f, NominalSpeed * 1.5f);`.

2. **FlightRange Target Broken for All 13 Katuri Ships + Hardcoded TwinBeam Faction (`TargetShip.cpp:41–42`, `FighterProjectile.cpp:159, 183`):**
   - `ATargetShip::BeginPlay()` sets `HullMesh->SetCollisionObjectType(FlightCombat::HullChannel(EShipFaction::Katuri))`.
   - When the player cycles `[ / ]` in FlightRange to any Katuri hull (`Vesper`, `Manta`, `Nautilus`, `Sickle`, etc.), `AFighterProjectile::InitProjectile()` sets `Collision` to block only `HullChannel(EShipFaction::Terran)` and ignore `KaturiHull`. Thus **all 13 Katuri ships cannot damage `ATargetShip`**!
   - Simultaneously, `AFighterProjectile::InitTwinBeam()` hardcodes `EShipFaction::Terran` and `UpdateTwinBeam()` hardcodes `Objects.AddObjectTypesToQuery(FlightCombat::HullChannel(EShipFaction::Katuri))`.
   - **Fix:** Have `ATargetShip` respond to `PlayerRoundChannel()` while setting `AFighterProjectile` player rounds in FlightRange (or via `ATargetShip` matching the opposing channel dynamically when player cycles ships) to hit `ATargetShip`, and derive `TwinBeam`'s enemy channel dynamically from `SourceFaction` (taken from `Shooter`).

3. **Special Weapon Ammo Leaks Across Missions & Fails to Restore on Retry (`FighterPawn.cpp:215–265`, `MissionOneDirector.cpp:582–684`):**
   - Neither `AFighterPawn::ResetFlightState()` nor `AMissionOneDirector::StartMission()` resets `ActiveWeaponMode`, `BeamAmmo`, `BoltAmmo`, or `RocketAmmo`.
   - Launching Mission 1 from the chooser after playing Mission 11 carries over all leftover Beam/Bolt/Rocket ammo; conversely, dying and pressing `R` to retry leaves you depleted of ammo you spent on the failed attempt.
   - **Fix:** Snapshot pre-mission ammo when starting/entering a mission so `RestartMission()` restores pre-mission ammo cleanly, and reset ammo to `0` (`Pulse`) when launching fresh from the Mission Chooser.

4. **Wasp Rammer 1,600 AOE Splash One-Shots Entire Capital Squadrons (`AIShip.cpp:155–166, 728`):**
   - `AAIShip::ForceExplode(true)` deals **1,600 damage** to *every* hostile ship within **11,000 cm (110 m)**.
   - Compare against `ShipCatalog.cpp`: `Bastion` = `1,060` total HP (`480+580`), `Haven` = `1,260` HP, `Lancer` = `690` HP, `Halberd` = `530` HP, and RS2 `Wasp` single-target contact damage = `200`. A single 15 m Wasp (105 HP) annihilates entire capital groups!
   - Also, Wasp detonation checks center-to-center `Dist < 2200 cm`, which is smaller than capital half-lengths (`3,200–5,800 cm`), so ContactDamage fires first (leaving Wasp at 5 HP inside the capital's hull before detonation).
   - **Fix:** Scale Rammer blast damage to `~350–450` (with linear distance falloff over `4,500 cm`, or direct contact radius `ShipLengthCm * 0.5 + TargetLength * 0.45`).

5. **Player Range Outclasses All AI & Radar (`FighterProjectile.cpp:21`, `ShipCatalog.cpp`):**
   - Player shots live `3.2 s` at `24,000–31,680 cm/s`, giving an effective range of **768 m (Pulse) to 1,014 m (Beam/Bolt)**—while enemy fighters top out at `190–230 m`, capitals at `260–300 m`, Twinbooms at `382.5 m`, and Fortress at `380 m` (and radar at `620 m`).
   - A player can park `450 m` outside Earth Fortress or Mars Outposts and destroy them with zero return fire (and `FlightCheck.cpp:462` already exploits `330–420 m` kiting!).
   - **Fix:** Tune player projectile lifespan to `~1.75–2.0 s` (`420–480 m` effective range, ~`550 m` for Beam/Bolt), keeping a satisfying player range advantage without allowing completely uncontested off-screen station sniping.

6. **Powerup Boundary Teleportation in M6–M12 (`SpacePowerup.cpp:113–116`):**
   - `constexpr float Bound = 52000.f` clamps every powerup to `±520 m` around world origin.
   - In M6–M10 (`LateMissionTrickleEdge = 64000`), M11 (`BaseLocation = -58000`, enemy line `+72000`), and M12 (`BaseLocation = -62000`, Fortresses `+56000`), powerups dropped at the front lines instantly snap `100–250 m` away from the wreck!
   - **Fix:** Derive the arena bounce bounds dynamically from the active mission's bounds (or center a generous `±95,000 cm` box on the mission sector).

7. **Config Dual Source of Truth (`SpaceFighterConfig.ini:14–36` vs `:121–126`):**
   - Both `[Player]` and `[Ship.vesper]` define `MaxSpeed`, `MaxShield`, `MaxHull`, and `FireCooldown`/`FireInterval`. `FighterPawn::ApplyConfig()` only reads `[Player]` and ignores `[Ship.vesper]`; cycling ships in FlightRange with `[ / ]` only swaps the mesh and `ModelScale`, never applying that ship's speed/HP/fire-rate profile.
   - **Fix:** Document `[Player]` vs `[Ship.*]` clearly (or in FlightRange, optionally apply the selected ship's spec scaled for pilot play so flying a `Bastion` feels heavy and flying a `Dart` feels nimble!).

8. **Damage/Durability Balance Notes (`ShipCatalog.cpp` vs `docs/rs2-gap-audit.md`):**
   - **Player DPS vs Capital HP:** Vesper fires 2 barrels × `26 dmg` every `0.14 s` = **371 DPS** (`742 DPS` with Double Fire; `1,000+ DPS` with Rockets + Double Fire + Salvo `144 dmg / 1.15s = 125 DPS`).
     - A `Dart` (`80 HP`) dies in `0.28 s` (2 volleys) — crisp and satisfying.
     - A `Bastion` (`1,060 HP`) dies in `~2.4 s` of sustained Vesper fire (or `~1.3 s` with Double Fire + Salvo).
     - `Earth Fortress` (`4,800 HP`) dies in `~10 s` solo.
   - **Shield Hit Audio Feedback Gap (`FighterPawn.cpp:477–498` vs `SpaceEffectActor.cpp:259`):** Player hull hits play `PlayLocal("HullHit", 0.33f)` (loud, centered cockpit cue), whereas player shield hits rely solely on `ASpaceEffectActor::SpawnShieldRipple()` playing spatial `Play("ShieldHit", 0.19f)`—which can get suppressed by the `0.09 s` global world cooldown during heavy battles! Adding a dedicated local cockpit `ShieldHit` cue when the player takes shield damage will dramatically sharpen damage awareness.

---

### 3.3 AI Behavior & Fleet Tactics

**Files inspected:** `AIShip.h/.cpp`, `MissionOneDirector.cpp`.

#### Findings & Concrete Measurements
1. **Dormant Carriers in M11–M12 (`AIShip.cpp:510–518`):**
   - Carrier launches (`Chrysalis`, `Calyx`, `Haven`) check `if (FactionAlive < 14)` before spawning a fighter.
   - In M11 (14 local allies + veterans vs 22 Wave-1 hostiles) and M12 (16 local allies + veterans vs 26 Wave-1 hostiles), both factions exceed `14` for almost the entire engagement! Carriers—which are explicitly highlighted in the M11 tactical brief (*"Fifty warships and five carriers clash across the rift. Burn down Havens and Bastions early"*)—**never launch a single fighter**!
   - Furthermore, launch budgets are tiny (`6` for Chrysalis/Haven, `4` for Calyx) vs RS2 (`20` Mites / `8` Mites / `5` Kestrels), and `Fortress` lacks fighter bays entirely (RS2: `18 Hornets + 18 Corsairs`).
   - **Fix:** Replace the global `< 14` cap with a per-carrier active-wing cap (e.g., max `4–6` active launched craft per carrier) plus a higher global safety cap (`40` per faction once O(N²) loops are fixed), and wire `bIsCarrier` / per-hull launch budgets into `FShipSpec`.

2. **Dead `bClearToJump` Variable Causes Tedious Mission 2 Escort (`AIShip.h:75`, `AIShip.cpp:589`):**
   - `DesiredSpeed = bClearToJump ? 3200.f : FMath::Clamp(Spec.MaxSpeed, 1250.f, 1600.f);`
   - `bClearToJump` is **never set `true` anywhere in the repository**. Across Mission 2's doubled corridor (`(-46000, -24000)` to `(+66000, +32000)` = **1,252 m**), evacuees take **78–100 seconds** to crawl to the Jump Point even after the player wipes every nearby raider.
   - **Fix:** Set `bClearToJump = true` on `EscortToJump` ships whenever no hostile is within `28,000 cm` (or when `bTrickleFinished && Hostiles == 0`), immediately doubling their sprint to `3,200 cm/s` and cutting dead escort time in half.

3. **Naive `AcquireTarget()` With Zero Threat Weighting or Hysteresis (`AIShip.cpp:199–252`):**
   - Targets are scored solely by `Dist2D` with a handful of flat multipliers (`0.30` for rammer-vs-capital, `0.80` for Terran-vs-transport, `0.50` if in weapon range, `0.55` for player in range).
   - **No hysteresis:** Two ships at nearly equal range cause AI to rapidly flip-flop headings every tick, preventing aligned firing (`Align > 0.87f`)!
   - **No threat/role awareness:** Anti-capital bombers (`Anvil`, `Bulwark`, `Talon`) chase nimble interceptors (`Mite`, `Dart`) instead of prioritizing cruisers/carriers/stations; interceptors ignore enemy bombers attacking allied transports/Citadels.
   - **Fix:** Store `TWeakObjectPtr<AActor> CurrentTarget` with a `0.4–0.7 s` retarget timer and a `0.82×` stickiness bonus on the current target; add role-based weights (bombers prefer large hulls/stations, interceptors prefer bombers/fighters attacking objectives, capitals prioritize capitals/threats in arc).

4. **`HoldBase` Ships Freeze Outside `PatrolRadius` (`AIShip.cpp:645–651`):**
   - If a `HoldBase` defender gets pushed beyond `PatrolRadius` by separation forces while engaging a threat, `DesiredSpeed` is forced to `0.f` and the ship never steers back toward `HomeLocation`.
   - **Fix:** When `Dist(HomeLocation, Loc) > PatrolRadius`, blend `DesiredDir` back toward `HomeLocation` instead of stalling at `0` speed.

5. **2D-Only Non-Swept Separation Clamped by `MaxSpeed` (`AIShip.cpp:780–798`):**
   - Separation ignores Z altitude (`Delta.Size2D()`)—so a fighter `24 m` above a capital ship still gets violently shoved sideways as if colliding!
   - Meanwhile, because `Course` is clamped to `MaxSpeed` and `AddActorWorldOffset(..., false)` doesn't sweep, slow capitals (`650–720 cm/s`) in M11–M12 pile into each other and clip through stationary outposts.
   - **Fix:** Weight separation falloff by `|Delta.Z|` (no horizontal repulsion when vertically separated by `> 1,400 cm`), and apply an un-clamped soft pushout specifically against stationary stations.

6. **AI Engines Never Animate Throttle, Strafe, or Boost (`AIShip.cpp` vs `BattleVFX.cpp:463`):**
   - `UBattleVFX::Throttle()` is only called by `AFighterPawn`. Every AI ship's engine plumes remain frozen at the default `Throttle = 0.45f, bBoost = false` whether stationary (`HoldBase`), retreating at `2.2×` speed, or ramming at `1.4×` speed.
   - **Fix:** Call `FX->Throttle(HullMesh, NormalizedSpeed, Behavior == EAIBehavior::Retreat || Behavior == EAIBehavior::Rammer, NormalizedStrafe)` in `AAIShip::Tick()` (or throttle at 10 Hz).

---

### 3.4 Campaign & Mission Design (Missions 1–12)

**Files inspected:** `MissionOneDirector.h/.cpp`, `MissionMenu.h/.cpp`, `FleetCheckpoint.h`.

#### Campaign Overview & Pacing Audit
| Mission | Mode | Opening Allies (Local) | Opening / Total Hostiles | Map Span | Key Issues Observed |
|---|---|---|---|---|---|
| **M1 Defilers** | Trickle (3 stages, 44s) | 5 | 2 + trickle (cap 13) | ~800 m | Solid opener; well-paced onboarding |
| **M2 The Gathering** | Escort + Trickle | 5 + vets | 2 + endless trickle until all jump | **1,252 m** | `bClearToJump` dead -> slow ~90–110s crawl; player 5–7× faster than convoy |
| **M3 System's Edge** | Assault + Regroup | 5 + vets | 19 (Outpost + Twinboom + 3 patrols) | ~960 m | Great RS2 tactical structure; first Twinboom shines |
| **M4 Transport Alley** | Interdiction Trickle (54s) | 4 + vets | 2 + Atlas trickle + 2 flank escorts | ~850 m | High tension, zero-escape fail condition; hard to spot lowest-HP Atlas without world health bars |
| **M5 Siege Lines** | 3-Side Ambush Trickle (56s) | 0 (5 fallback) + vets | 3 (2 Twinbooms) + trickle | ~920 m | Strong ambush feel; relies heavily on M4 survivors unless standalone |
| **M6 Desperate Times** | Citadel Defense Trickle (64s) | 7 (2 Citadels + 5) + vets | 3 + heavy siege trickle | ~1,100 m | Good escalate into Lancers/Halberds/Bastions |
| **M7 Starbase 69** | Convoy + 3 Fixed Waves | 5 (SB69 + 4) + 12 Nymphs + vets | 7 + 7 + 9 = 23 | ~1,150 m | `InitialAllies` omits Nymphs; Wave 2/3 timers (`40s/44s`) can stack; Nymphs don't dodge Twinbooms |
| **M8 Carrier Battle** | 3 Fixed Waves | 8 (2 carriers) + vets | 7 + 7 + 8 = 22 (+launches) | ~1,200 m | Fun carrier duel, though `DeployVeterans()` runs after local fleet; wave timers (`44s/48s`) |
| **M9 God of War** | 3 Outposts + Reserve | 6 (1 carrier) + vets | 13 + 6 reserves = 19 | ~1,250 m | Intro camera ignores `LateMissionSpawnScale` (`MissionOneDirector.cpp:2236`) |
| **M10 Apocalypse Now** | Fortress + Outpost + Reserve | 8 (1 carrier) + vets | 15 + 5 reserves = 20 | ~1,300 m | Great Earth bombardment finale, but finale text duplicates bottom HUD prompt |
| **M11 Crimson Armada** | 3 Massive Fixed Waves | 14 (4 carriers) + vets | 22 + 14 + 14 = **50** | **~1,500 m** | Carriers dormant (`<14` cap); veterans spawn 1.5 km back; O(N²) lag spike |
| **M12 Apocalypse Outpost** | Twin Fortress + 3 Outposts + 2 Reserve Waves | 16 (4 carriers) + vets | 26 + 16 + 16 = **58** | **~1,600 m** | Up to **75–94 simultaneous ships**; carriers dormant; extreme O(N²) + dynamic light bottleneck |

#### Specific Campaign Bugs & Design Opportunities
1. **AI Ally Kills Inflate Player `Kills` & `Score` (`MissionOneDirector.cpp:2639–2645`):**
   - `NotifyShipDestroyed()` increments `Kills++` and `Score += (MaxShield + MaxHull) * 2.5f` for *every* Terran death, regardless of whether the player even touched the ship. In M11–M12, allied warships score 30+ kills automatically.
   - Meanwhile `AIShip::bLastHitByPlayer` (used for powerup drops) is never cleared once set, so grazing a Fortress 60 seconds before allies kill it still counts as a player kill.
   - **Fix:** Track `PlayerDamageDealt` (or `LastPlayerHitTime` within 6 seconds) on `AAIShip`. Separate `PlayerKills` vs `FleetKills` on the debrief screen, and award full kill score only when the player dealt the killing blow or >= 25% damage!
2. **Veteran Spawn Depth Starves Late Battles (`MissionOneDirector.cpp:520–533`):**
   - `DeployVeterans()` places 5 ships per rank at `Rear - Rank * 7600.f` behind `BaseLocation` (`Rear = -20500` for M7+).
   - Carrying 20 surviving ships from M11 into M12 puts Rank 3 at `X = -105,300 cm`, roughly **1,600 m** away from the Apocalypse Fortresses (`+56,000`). At `680–950 cm/s`, veteran carriers and Mantas take **2.5–4 minutes** just to reach combat!
   - **Fix:** Use wider wing formations (`8–10` ships per rank, staggered in `Y` along `±30,000 cm` and `±1,800 cm` Z, with `Rear = -9,000`, `RankStep = 4,500`) and cap carried-over veterans cleanly (or place excess veterans into a mid-mission allied reinforcement jump-in!).
3. **`InitialAllies` & HUD Counter Desync (`MissionOneDirector.cpp:991`, `AIShip.cpp:530`):**
   - In M7, `SpawnSupplyPair()` runs after `DeployVeterans()`, adding Nymphs to `AlliedShips` without updating `InitialAllies`. Similarly, carrier-launched craft (`SpawnCarrierCraft`) append to `AlliedShips`, causing the HUD to display impossible fractions like `FLEET 19 / 14`.
   - **Fix:** Track `bIsCarrierCraft` and `bIsTransport` separately from core `InitialAllies` (or increment `InitialAllies` / display `FLEET + WINGS`).
4. **Overwritten Victory Copy & Weak Debrief (`MissionOneDirector.cpp:2617–2620`, `SpaceFighterHUD.cpp:146–198`):**
   - `EnterEndPhase()` overwrites every custom victory `CaptionBody` string in M1–M11 with `"%d allied ships ready for Mission %d"`, making the per-mission victory messages dead strings.
   - Victory/Defeat screens only show `Kills` and `Score`—no mission duration, fleet survival breakdown (which hulls survived to carry forward!), damage taken, or rank/grade (`S / A / B / C`).
5. **No Fleet Roster Visibility in Mission Chooser (`SpaceFighterHUD.cpp:47–128`):**
   - Clicking a mission with a green diamond only says `"Saved fleet available"`—it doesn't show *which* ships are in that checkpoint (`2× Nautilus, 1× Manta, 3× Sickle`) or offer a `"Clear Save / Fresh Start"` option.

---

### 3.5 HUD, UI & Player Feedback

**Files inspected:** `SpaceFighterHUD.h/.cpp`, `FlightDisplay.h`, `FlightInstruments.cpp`, `FlightContacts.cpp`.

#### Findings & Concrete Measurements
1. **No Health Bars on Non-Locked Ships (`FlightContacts.cpp:163–179`):**
   - Only `LockedTarget` gets a shield/hull bar. All other on-screen ships display only a tiny chevron (enemy) or diamond (ally).
   - In M4 (stopping 10+ Atlas transports), M7 (protecting 12 fragile Nymphs), and M11–M12 (focus-firing wounded Havens/Bastions), players have zero at-a-glance triage information.
   - **Fix:** Draw slim, unobtrusive `34×3 px` shield/hull micro-bars directly under any damaged ship (`HP < 99%`) or objective ship (transports, carriers, stations), keeping pristine fighters clutter-free.
2. **Missing 3D Elevation Readability for Contacts (`FlightContacts.cpp:27–62, 134–147`):**
   - The player gets a crisp dashed vertical drop-line to `Z = 0` in `Tactical25D`, but **enemies and allies have zero elevation cues**.
   - With `FormationAltitude = ±24 m` (allies biased `-0.30`, enemies biased `+0.30`) and `PilotAltitude = ±36 m`, dodging Twinboom lasers or lining up vertical shots relies on guesswork unless you stare at the altitude gauge (the exact open playtest question in `docs/game-plan.md:27`!).
   - **Fix:**
     - Add a `ΔZ` tag (`+14 m` cyan / `-9 m` amber) inside `TargetLock`'s info box next to distance.
     - Draw subtle vertical elevation stems (dashed line to `Z = 0`) on the `LockedTarget` and any active `Twinboom` in `Tactical25D`.
     - Add tiny up/down elevation ticks (`^` / `v`) next to radar blips whose `|DeltaZ| > 10 m`.
3. **Radar Range Overflow & Flat Iconography (`FlightInstruments.cpp:14–96`):**
   - Hardcoded `Range = 62000.f` (`620 m`) saturates on M2 (`1,252 m`), M6–M10 (`640–1,300 m`), and M11–M12 (`1,500–1,600 m`), clamping half the battlefield onto the rim of the dial.
   - Fighters, cruisers, carriers, and battleships all render as identical 5 px triangles/diamonds.
   - **Fix:**
     - Add a radar range toggle (e.g., `N` or auto-zoom by mission: `620 m` / `1,100 m` / `1,600 m`) with the active scale shown on the label (`RADAR / 1.2 km`).
     - Differentiate ship classes on radar: tiny triangle (fighter), larger filled chevron/hex (cruiser/battleship), double-chevron/bordered diamond (carrier), bordered square (station).
4. **Single-Threat `Incoming()` Warning & Missing Directional Hit Arc (`FlightContacts.cpp:64–98, 125–133`):**
   - `Incoming()` renders only the single closest seeker/rocket (`Tracking`). In M5/M8/M11–M12, 3–5 seekers/rockets frequently track the player from different quadrants simultaneously.
   - Taking damage flashes all four screen edges uniformly (`Flash`), giving zero directional feedback on which side you were hit from.
   - **Fix:** Render up to **3 concurrent threat chevrons** (displaying distance text only for the nearest one to keep clutter low), and tint/brighten the screen-edge hit vignette on the quadrant of `DamageCauser`.
5. **Minor Layout & Wrapping Bugs (`SpaceFighterHUD.cpp:253`, `FlightDisplay.h:102–118`):**
   - `%02d RETURNING` in `MissionPanel()` draws right-aligned from `Right - 328` while the dark fade panel starts at `Right - 350`, causing the text to bleed leftward onto raw starfields. Widen the score/kills fade strip to `460 px` when `ReturningCount > 0`.
   - `FDisplay::Wrap()` only bisects a line *once* (`I--` without re-checking the two halves), so long strings that need 3+ lines stay overly wide and get shrunk by `MaxWidth`. Make `Wrap()` greedy word-wrap per line.
6. **Accessibility Opportunities:**
   - Currently red (`Coral`) vs cyan (`Cyan`) vs amber (`Amber`) carries faction/objective meaning; offering a **Colorblind Palette** toggle in Options (e.g., Blue/Orange high-contrast or Deuteranopia/Protanopia presets) and a **HUD Scale** slider (`85%–125%`) is trivial because all palette colors live centrally in `FlightDisplay.h:17–26`.

---

### 3.6 Audiovisual Polish, VFX, Environment & Shaders

**Files inspected:** `BattleVFX.h/.cpp`, `BattleAudio.h/.cpp`, `SpaceEffectActor.h/.cpp`, `SpaceEnvironment.h/.cpp`, `SpaceDebris.cpp`, `unreal/shaders/*.ush`.

#### Findings & Concrete Measurements
1. **`SFX_AmbientSpace` Completely Ignores `MasterVolume` (`SpaceEnvironment.cpp:211–216`):**
   - Spawned once in `BeginPlay()` via `UGameplayStatics::SpawnSound2D(GetWorld(), Ambience, 0.16f, ...)` without storing the `UAudioComponent*` or querying `USpaceMenuSubsystem::GetMasterVolumeForWorld()`. Setting Master Volume to `0%` leaves ambient space drone playing at full volume.
   - **Fix:** Store `TObjectPtr<UAudioComponent> AmbientAudio` on `ASpaceEnvironment` (or move it into `UBattleAudio`) and scale its volume smoothly with `MasterVolume`.
2. **Zero Music / Dynamic Combat Score (`BattleAudio.cpp`):**
   - All 41 audio assets are SFX/ambience (`tests/test_media.py:21–28`). While the SFX mix is crisp and punchy, prolonged 3–5 minute fleet battles in M8–M12 feel sonically sparse between weapon bursts.
   - **Fix:** Add a lightweight interactive music layer in `UBattleAudio` (3–4 seamless stems: Menu/Briefing ambient synth, Standard Combat pulse, Capital/Armada intense layer triggered by alive hostile count/capital presence, plus Victory/Defeat stingers) with a separate `Music Volume` slider in Options.
3. **`PlayTwinBeam()` Static Attenuation (`BattleAudio.cpp:124–144`):**
   - `PlayTwinBeam()` calculates distance once at ignition (`SpawnSoundAttached(..., bPilot ? nullptr : Mix->Directional)` with `bAttenuate = false` on `Directional`!). If a Twinboom starts firing 480 m away and you boost right next to it, the beam stays silent; if it starts near you and you boost 500 m away, it stays loud for the full 4 seconds.
   - **Fix:** Enable smooth distance attenuation on `TwinLaser` (or update the attached `UAudioComponent` volume inside `AFighterProjectile::UpdateTwinBeam()`).
4. **Hit-Feedback & Destruction Polish:**
   - **Capital ship death spectacle:** Currently a `Fortress` (`ExplosionScale = 8.5`) pops in a single `ASpaceEffectActor::SpawnExplosion` frame. Adding a 1.5–2.5 s **multi-stage death sequence** (3–5 cascading secondary hull detonations + slow tilt/flicker before final core shockwave) for capitals and stations (`ShipLengthCm > 4500`) would transform M3, M8, M9, M10, and M12!
   - **Shield-break visual cue:** When a ship's shields drop from `>0` to `0`, spawn a distinct high-contrast crackling shield-collapse ring (larger scale + white-cyan flash) so players immediately see when an enemy's hull is exposed.
   - **Directional thruster cues on AI & lateral RCS puffs:** `BattleVFX.cpp:346–352` already implements awesome strafe nozzle gimbal/deflection for the player; feeding AI throttle/strafe into `BattleVFX` + adding subtle cold-gas/plasma side RCS puffs during `Q/E` strafe and `R/F` climb/dive would elevate flight feel further.
5. **M11–M12 Sector Visual Identity (`SpaceEnvironment.cpp:252–270`):**
   - Mission 11 (`Proxima Rift`) reuses `Mars` + `Sky_CrimsonRift`, and Mission 12 (`Apocalypse Outpost`) reuses `Centauri` + `Sky_EmeraldVeil`.
   - Giving M11 a dramatic close-up crimson binary-star corona / dense asteroid rift and M12 a fractured/scorched ringed world or dark nebula eclipse would visually crown the campaign climax without needing new planetary maps (just new `FWorldAppearance` lighting/ring/corona combinations and shader parameters!).

---

### 3.7 Performance, Scalability & Potential Bugs (50–90+ Ship Battles)

**Files inspected:** `AIShip.cpp`, `FighterProjectile.cpp`, `FighterPawn.cpp`, `SpaceEffectActor.cpp`, `SpaceDebris.cpp`, `FlightContacts.cpp`, `FlightInstruments.cpp`.

#### Bottleneck 1 — Per-Tick O(N²) and O(P²) `TActorIterator` Storms
In a peak M11–M12 battle (**~70–90 active `AAIShip`s**, **~300–500 active `AFighterProjectile`s**, **~60–90 player bolts with Double Fire**):

| Call Site | Complexity | Executions / Frame | Est. Iterations / Frame (M12 Peak) |
|---|---|---|---|
| `AIShip.cpp:206` (`AcquireTarget`) | O(N) per ship | N (~80) | **~6,400** `TActorIterator<AAIShip>` steps |
| `AIShip.cpp:482` (Contact damage) | O(N) per ship | N (~80) | **~6,400** `TActorIterator<AAIShip>` steps |
| `AIShip.cpp:781` (Separation) | O(N) per ship | N (~80) | **~6,400** `TActorIterator<AAIShip>` steps |
| `FighterProjectile.cpp:268` (Interception) | O(P_all) per player shot | P_player (~75) | **~26,250** `TActorIterator<AFighterProjectile>` steps |
| `FighterPawn.cpp:912` (Mouse Z-snap) | O(N) | 1 | ~80 |
| `FlightContacts.cpp:70, 159` + `FlightInstruments.cpp:64, 86` | O(2N + P + Powerups) | 1 | ~500+ |
| **Total `TActorIterator` walks per frame** | | **~320+ full world actor scans/frame** | **~46,000+ actor checks/frame** |

Remember: `TActorIterator<T>` does not iterate a pre-filtered array of `T`; it walks `UWorld`'s level actor lists with `IsA()` checks! Doing **320+ full-world actor scans every frame** destroys CPU frame times in M11–M12 on both Windows and macOS.

#### Proposed Solution: `UCombatRegistrySubsystem` + 2D Spatial Hash Grid
Create a lightweight `UWorldSubsystem` (`UCombatRegistrySubsystem`) that maintains:
- Flat contiguous arrays: `TArray<AAIShip*> KaturiShips`, `TerranShips`, `AllShips`; `TArray<AFighterProjectile*> HostileRounds`, `PlayerRounds`; `TArray<ASpacePowerup*> Powerups` (registered in `BeginPlay`/init, swap-removed in `EndPlay`/destroy).
- A simple fixed-cell 2D uniform grid (e.g., `CellSize = 4,000 cm` for ships, `CellSize = 2,000 cm` for hostile projectiles) rebuilt once per tick in `TG_PrePhysics` in O(N + P) time (~0.02 ms!).
- **Immediate gains:**
  - `FighterProjectile` interception only queries the 1–4 grid cells touched by `[PrevLocation, CurLocation]` against `HostileRounds` — reducing **26,250 checks/frame to ~150 checks/frame (>150× speedup)**!
  - `AIShip` separation & contact damage only query the 9 neighboring ship grid cells — reducing **12,800 checks/frame to ~400 checks/frame (>30× speedup)**!
  - `AIShip::AcquireTarget()` iterates only the opposing faction's flat `TArray<AAIShip*>` AND is throttled to run every `0.25–0.35 s` (staggered by ship index) instead of every frame — reducing **6,400 checks/frame to ~100 checks/frame (>60× speedup)**!
  - HUD (`FlightContacts`, `FlightInstruments`) and `FighterPawn` read the flat arrays directly with zero `TActorIterator` calls.

#### Bottleneck 2 — Dynamic `UPointLightComponent` Explosion
- `FighterProjectile.cpp:139`: Every player round AND every AI round with `BoltScale > 1.2f` (which is **every capital ship & station shot**, `ShipLengthCm > 4500` -> `BoltScale = 1.45`!) activates a dynamic `UPointLightComponent` (`AttenuationRadius = 1700 cm`).
- `SpaceEffectActor.cpp:20`: Every `WarpFlash`, `ShieldRipple`, and `ShipExplosion` spawns a `UPointLightComponent` (`4,200–9,200 cm` radius).
- `SpacePowerup.cpp:27`: Every powerup spawns a `UPointLightComponent` (`4,500 cm` radius).
- `FighterPawn.cpp:323`: Every player `Engine_*` socket spawns a `UPointLightComponent` (`2,600 cm` radius).
- In M11–M12, this easily creates **100–250+ concurrent dynamic point lights** in UE 5.9's deferred light grid—causing heavy GPU `LightGridInjection` and base-pass shading overhead!
- **Fix:**
  - Remove `UPointLightComponent` from `AFighterProjectile` entirely (or restrict to a global pool of max **8–12** nearest/brightest combat flash lights managed by `UBattleVFX` / `UCombatLightPool`!). Emissive additive shaders + UE bloom already supply the visual glow at near-zero cost.
  - Pool `ASpaceEffectActor` and cap active `ShieldRipple` to **1 per ship** (refreshing its `Life` and `Contact` vector on repeated hits instead of spawning 8 stacked actors/lights on one Bastion!).
  - Cache `M_WarpPortal`, `M_ExplosionCore`, `M_ShockwaveRing`, and `M_ShieldHit` material pointers once instead of calling `LoadObject<>` on every hit.

#### Bottleneck 3 — `SpaceDebris.cpp` 100 Individual `UProceduralMeshComponent`s
- `SpaceDebris.cpp:58–83` creates `20 × 5 = 100` separate `UProceduralMeshComponent` objects (~64,500 triangles, **100 draw calls**) and calls `SetWorldLocationAndRotation` 100 times per frame, plus `Dust->BatchUpdateInstancesTransforms(0, DustTransforms, true, true, true)` every frame on 720 instances.
- **Fix:** Bake 4 distinct procedural rock archetypes into static/instanced meshes (or 4 `UInstancedStaticMeshComponent`s, 25 instances each = **4 draw calls total** instead of 100) and update transforms in a single `BatchUpdateInstancesTransforms` call.

#### Bottleneck 4 — Additional Edge-Case Bugs Cataloged
- **`AFighterProjectile::InitProjectile` vs `bPlayerOwned` (`FighterProjectile.cpp:113`):** Uses `Cast<AFighterPawn>(InOwner) != nullptr` — fine unless a player deploys an autonomous drone/turret later.
- **`MissionOneDirector.cpp:567` (`SpawnFleetShip`):** In M4–M12, `SpawnWarpFlash` fires immediately on every opening ship during `SetupMissionCombat` (even inside `IntroCutscene` while ships are frozen with `SetActorTickEnabled(false)`), spawning 42+ simultaneous warp-flash `ASpaceEffectActor`s + 42 point lights on frame 1 of M12!
- **`BattleVFX.cpp:518` (`Particles`):** Unbounded `TArray<FParticle>` without a hard ceiling; cap at e.g. `1,200` particles (dropping oldest sparks first) so simultaneous multi-capital explosions in M12 never spike vertex buffer allocations.
- **`AIShip.cpp:742`:** `FMath::Abs(DesiredSpeed) / Spec.MaxSpeed` divides by `Spec.MaxSpeed` without `FMath::Max(1.f, Spec.MaxSpeed)` guard (safe today only because `MaxSpeed <= 1` sets `StationaryOutpost`, fragile under custom INI edits).

---

### 3.8 Code Architecture, Maintainability, Testing & Pipeline

**Files inspected:** `MissionOneDirector.h/.cpp`, `MissionMenu.h/.cpp`, `FlightCheck.cpp`, `EffectsReview.cpp`, `GameConfig.cpp`, `tools/self_review.py`, `tools/build_windows.ps1`, `tests/test_fleet.py`, `tests/test_media.py`, `docs/game-plan.md`, `AGENTS.md`.

#### Findings & Concrete Measurements
1. **`MissionOneDirector` Monolith (3,637 + 480 + 378 + 77 = 4,572 lines across 4 `.cpp` files for ONE `AActor` class):**
   - `AMissionOneDirector` simultaneously owns:
     1. All 12 mission spawn layouts & 12 hand-coded intro cutscenes (`SetupMissionCombat`, `StartM1Wave..StartM12Reinforcements`, `UpdateM1Intro..UpdateM12Intro`, `UpdateM10Finale`).
     2. The trickle spawner & powerup drop tables.
     3. Campaign progression & `UFleetCheckpoint` save/load.
     4. Mission Menu UI state and mouse/keyboard input (`MissionMenu.cpp`).
     5. Five automated review/test harnesses (`UpdateSelfReview`, `UpdateSelfReviewCampaign`, `CheckFlight`, `UpdateEffectsReview`, `UpdateInstrumentReview`, `UpdateFleetReview`) plus JSON telemetry serialization.
   - **Refactoring blueprint:**
     - Extract **`UMissionDefinition` / `FMissionSpec`** (data struct or DataTable/DataAsset per mission): sector ID, base/jump coordinates, intro camera keyframes, drop table, local ally roster, objective stations, and wave/trickle stages. This collapses ~1,800 lines of repetitive C++ into clean, declarative data!
     - Extract **`USelfReviewSubsystem`** (or editor-only test runner) so shipping builds don't carry ~1,100 lines of storyboard/screenshot orchestration inside the live campaign director.
     - Extract **`UFleetRosterSubsystem`** (checkpoint save/load, veteran deployment, mission scores/ranks).
2. **`SpaceFighterConfig.ini` Ergonomics & Validation (`GameConfig.cpp`):**
   - Unknown section/key names are silently ignored (`GameConfig.cpp:74–198`)—a typo like `PlayerMaxSpeeed=8000` fails silently with zero feedback.
   - `FSpaceGameConfig::GetLoadedConfigPaths()` already exists (`GameConfig.h:108`) but is never surfaced in Options or the log with paths!
   - **Fix:** Log `UE_LOG(LogTemp, Warning, TEXT("SpaceFighterConfig: unknown key [%s] %s in %s"), ...)` on unrecognized keys; add a `"RELOAD CONFIG"` button in the Pause Menu Options tab (plus display active config file count/path) so players and designers can tune INI live without restarting!
3. **Testing & CI Blind Spots (`FlightCheck.cpp`, `tools/self_review.py`):**
   - `FlightCheck.cpp` tests M1–M12, C1–C10, R/F evasion, Tab cycling, and Mission Menu, **but never tests**:
     - `FlightRange` map (`ATargetShip` hit registration across both Terran and Katuri ships — would have immediately caught bug `P0-3`!).
     - `GameMenu` Options toggles, key rebinding, and `SpaceSettingsSave` round-trip.
     - `SpaceFighterConfig.ini` override application (e.g., `ProjectileSpeed = 40000` clamping bug `P0-4`!).
     - Frame-time performance assertions during M11–M12 peak ship counts.
   - `tools/self_review.py` `campaign` suite only captures M4–M10 (`01_m4` through `07_m10` + `08_starbases_closeup`); **M11 (`Crimson Armada`) and M12 (`Apocalypse Outpost`) have zero automated visual or telemetry captures!**
4. **Documentation Drift Spotted:**
   - `docs/game-plan.md:18` still says `"Hold V or B to move up or down by up to 36 m"` (keys were changed to `R` / `F`).
   - `docs/game-plan.md:121` says `"Play Missions 1–10 end-to-end"` (campaign now has 12 missions).
   - `docs/fleet.jpg` still depicts 25 ships instead of the current 28 (already noted in `game-plan.md:126`).
   - `docs/rs2-gap-audit.md:57` says `"fleet carry-over extended across Missions 1–10 and Missions 1–10 covered in FlightCheck.cpp"` (now Missions 1–12).

---

## 4. Quick Wins Checklist (< 1 Day Each)

These high-leverage fixes can each be implemented and verified in a few hours:

- [ ] **Fix FlightRange `ATargetShip` collision & `TwinBeam` faction symmetry** (`TargetShip.cpp:41`, `FighterProjectile.cpp:159, 183`) — unbreaks shooting the range dummy with all 13 Katuri vessels.
- [ ] **Fix `UProjectileMovementComponent::MaxSpeed` silent 32k clamp** (`FighterProjectile.cpp:42, 141`) — set `Movement->MaxSpeed = FMath::Max(32000.f, NominalSpeed * 1.5f)`.
- [ ] **Fix `ComputeLeadPoint()` speed for Beam/Bolt/Rockets** (`FighterPawn.cpp:544`) — use the active weapon mode's actual velocity so the gold lead ring is accurate for all 4 weapons.
- [ ] **Rebalance `ThrustAcceleration` vs `PassiveDrag`** (`SpaceFighterConfig.ini:16–20`, `FighterPawn.h:61–69`) — let forward thrust reach `MaxSpeed` (`7200`) cleanly and keep forward speed >= pure lateral strafe.
- [ ] **Wire up `bClearToJump` in Mission 2** (`MissionOneDirector.cpp:2400+`) — flip `bClearToJump = true` when no enemy is within `280 m`, cutting M2 dead escort time in half.
- [ ] **Fix dormant carriers in M11–M12** (`AIShip.cpp:517`) — replace `FactionAlive < 14` with per-carrier active-craft budget so Chrysalis, Calyx, and Haven actually launch fighters in M11–M12.
- [ ] **Nerf `Wasp` 1,600 AOE capital-oneshot splash** (`AIShip.cpp:162, 728`) — reduce to `350–450` with falloff and trigger on hull-surface clearance rather than center distance `< 2200`.
- [ ] **Fix `ASpacePowerup` `Bound = 52000` teleport & R/F Z-altitude pickup miss** (`SpacePowerup.cpp:113, 133`) — expand bounds to `±95,000` (or mission bounds) and check 2D distance `<= 1850` with `|DeltaZ| <= 4000`.
- [ ] **Reset/snapshot pilot weapon ammo across missions & retries** (`FighterPawn.cpp:215`, `MissionOneDirector.cpp:582`) — prevent M11 rockets leaking into M1 and restore pre-mission ammo on Retry.
- [ ] **Fix `SFX_AmbientSpace` ignoring `MasterVolume`** (`SpaceEnvironment.cpp:213`) — store `UAudioComponent*` and update volume when Master Volume changes.
- [ ] **Fix `Options` Camera Mode double-click desync + add Options/Quit to Opening Menu** (`GameMenu.cpp:551`, `MissionMenu.cpp:53`, `SpaceFighterHUD.cpp:62`).
- [ ] **Fix `SetCutsceneControl(false)` collision downgrade & dead `CameraLagSpeed` line** (`FighterPawn.cpp:56, 183`).
- [ ] **Animate AI engine plumes with live `UBattleVFX::Throttle()`** (`AIShip.cpp:790`) — instant visual life on every AI ship in 3 lines of code.
- [ ] **Fix `ActionChase` crosshair parallax** (`FlightContacts.cpp:102`) — project `GetActorLocation() + GetAimDirection() * 18000` instead of static `(W/2, H/2)`.
- [ ] **Fix `MissionPanel` `%02d RETURNING` backdrop overflow & `FDisplay::Wrap()` multi-line wrapping** (`SpaceFighterHUD.cpp:253`, `FlightDisplay.h:102`).
- [ ] **Add `ΔZ` readout on `TargetLock` & unknown-key warnings in `GameConfig.cpp`** (`FlightContacts.cpp:42`, `GameConfig.cpp:70`).

---

## 5. Recommended Multi-Phase Roadmap

### Phase 1 — Stability, Bug Fixes & 60 FPS Fleet Scalability (1–1.5 Weeks)
**Goal:** Eliminate every functional bug and make 80+ ship M11–M12 battles run silky smooth at 60+ FPS.
1. Execute the P0 bug fixes from the Quick Wins checklist (`ATargetShip`, `TwinBeam`, `MaxSpeed`, `SpacePowerup`, ammo reset, `bClearToJump`, carrier cap, `Wasp` splash, `AmbientSpace` volume, Options camera toggle, Opening Menu Options/Quit).
2. Implement **`UCombatRegistrySubsystem`** with flat per-faction arrays and a 2D uniform spatial hash grid; migrate `AIShip`, `FighterProjectile`, `FighterPawn`, `FlightContacts`, and `FlightInstruments` off per-tick `TActorIterator` loops.
3. Pool **`ASpaceEffectActor`**, cache effect materials, coalesce per-ship `ShieldRipple` to 1 active instance per ship, and replace per-projectile `UPointLightComponent`s with a capped 12-light combat flash pool.
4. Convert **`SpaceDebris.cpp`** asteroids from 100 `UProceduralMeshComponent`s to 4 `UInstancedStaticMeshComponent` archetypes.
5. Add M11–M12 visual/telemetry shots + frame-time checks to `tools/self_review.py` and FlightRange + Config checks to `FlightCheck.cpp`.

### Phase 2 — Combat Feel, 3D Readability & HUD Elevation (1–2 Weeks)
**Goal:** Make both cameras feel razor-sharp and give pilots effortless situational awareness in chaotic 2.5D+Z battles.
1. Tune flight acceleration/drag (`ThrustAcceleration`, `PassiveDrag`, `StrafeAcceleration`), fix `ComputeLeadPoint()` for all 4 weapon modes, and rebalance player projectile lifespan (`~450–550 m`) so stations can't be sniped off-radar.
2. Upgrade **`ActionChase`** with true projected bore-sight reticle and optional smooth mouse-yaw steering.
3. Upgrade **HUD & Radar**:
   - Micro shield/hull bars on damaged and objective ships (`Atlas`, `Nymph`, carriers, capitals).
   - 3D elevation stems on locked target & active Twinbooms + `ΔZ` tag on `TargetLock` + radar elevation ticks.
   - Toggleable/adaptive radar zoom (`620 m` / `1.2 km` / `1.6 km`) and class-distinct icons (fighter / capital / carrier / station).
   - Multi-threat `Incoming()` arrows (up to 3) + directional damage-source vignette + cockpit `ShieldHit` cue.
   - Colorblind palette presets & HUD scale slider in Options; live `"RELOAD CONFIG"` button displaying loaded INI paths.
4. Fix player kill-credit attribution (`PlayerKills` vs `FleetKills`), compact `DeployVeterans()` rank formations in M11–M12, show saved fleet roster in the Mission Chooser, and add a rich Victory/Defeat mission debrief panel.

### Phase 3 — Smarter Fleet AI, Audio/Music & Clean Architecture (2–3 Weeks)
**Goal:** Elevate tactical spectacle and pay down structural debt before expanding features.
1. **AI tactical upgrade (`AIShip.cpp`):** Target hysteresis + threat-ratio scoring, role-driven priorities (bombers vs interceptors vs broadside capitals), 3D-aware separation, `HoldBase` return-to-post steering, and dynamic AI engine plumes (`UBattleVFX::Throttle`).
2. **Spectacle & Audio:**
   - Multi-stage cascading death explosions for capitals/starbases (`ShipLengthCm > 4500`) and shield-collapse VFX bursts.
   - Dynamic multi-stem soundtrack in `UBattleAudio` + separate Music Volume slider + continuous attenuation on 4-second `TwinLaser` beams.
   - Distinct celestial setups for M11 (`Proxima Rift`) and M12 (`Apocalypse Outpost`).
3. **Architecture refactor:**
   - Decompose `MissionOneDirector.cpp` (3,637 lines) into data-driven `FMissionSpec` definitions, `UFleetRosterSubsystem`, and an editor-isolated `USelfReviewSubsystem`.
   - Update all affected docs (`docs/game-plan.md`, `docs/rs2-gap-audit.md`, `README.md`, `docs/fleet.jpg`).

### Phase 4 — RS2 Parity & Replayability Expansions (3–4+ Weeks)
**Goal:** Transform the 12-mission campaign into a deeply replayable space action title.
1. **Destructible Subsystems & Carrier Quotas (`C7`/`C11`):** Independent per-mount weapon timers on capitals/stations, destructible Fortress/Outpost rocket launchers and fighter bays, and RS2-accurate carrier launch/reclaim quotas.
2. **Difficulty Tiers, High Scores & Skirmish Mode (`M4`/`M5`):** Easy / Normal / Hard / Insane presets (cleanly layered on `FSpaceGameConfig` multipliers!), persistent per-mission high scores & `S/A/B/C` medals, and a Custom Fleet Battle / Endless Wave Skirmish mode reusing the 28-ship catalog.
3. **Interactive World Hazards (`M1`/`M2`):** Defendable/destructible mission planets (Sirius Prime, Tarymar, Earth) with multi-stage orbital devastation, and collidable/shatterable meteor hazards in select sectors.
4. **Full Gamepad / Twin-Stick Support:** Complete controller navigation for flight, aiming, vertical evasion, pause menu, and mission chooser.
