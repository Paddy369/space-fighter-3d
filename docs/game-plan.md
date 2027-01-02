# Game plan

The campaign has 21 missions and two maps (`MissionOne` and `FlightRange`).
You fly the Katuri Vesper. Controls are in the [README](../README.md) and the
systems behind them in the [Unreal guide](unreal.md).

## Campaign encounters

| Mission | Orders and threats |
| --- | --- |
| 01 Defilers | Defend Sirius Prime through a shorter three-stage attack. Practise strafing against Darts before bombers arrive. |
| 02 The Gathering | Cover departing pairs across the doubled escort corridor. Get at least one ship through and clear the remaining raiders. |
| 03 System’s Edge | Four Terran groups hold the corners of a wide sector. You arrive 490 m from the southeast picket, the fleet’s first fight, while two squads regroup at the outpost under Twinboom cover. When the outpost falls a courier runs with your position. If it jumps, a patrol answers. |
| 04 Transport Alley | Stop every Atlas. A western Kestrel and eastern Corsair cover successive convoys. Destroy the escorts too. |
| 05 Siege Lines | Break a two-sided Twinboom ambush, then face rocket wings and Lancers. A standalone start provides a five-ship wing. |
| 06 Desperate Times | Keep at least one of two Citadels alive. Bombers give way to Lancers, Halberds and Bastions. In the last wave a Citadel sends out four shuttles. Bonus: get three away. |
| 07 Starbase 69 | Deliver at least six of twelve supplies. Twinbooms cross the convoy in the second wave. Protect the base and clear all raiders. |
| 08 Carrier Battle | Destroy three Haven groups. Twinbooms screen the first and last groups. |
| 09 God of War | Destroy all three Mars outposts and their defenders. A breach or the 40-second timer brings Twinboom reserves. From 14 s on, guns on the surface fire into a marked circle as long as an outpost stands. They hit Terrans too. Bonus: never get caught. |
| 10 Apocalypse Now | Break through the Twinboom pickets. Destroy the fortress, the outpost and the home fleet including its reserves. |
| 11 Crimson Armada | Deep-space fleet battle across the Proxima Rift: 14 local Katuri warships + veterans against three massive Terran armadas (50+ vessels). |
| 12 Apocalypse Outpost | Total war against twin Apocalypse Fortresses, three orbital outposts, and three waves of heavy Terran battlefleets (58+ targets). |
| 13 No One Left Behind | Save at least one of three stranded warships. Each restarts after seven quiet seconds and joins you. Then destroy the hunter carrier. Bonus: sink it before its escort arrives. |
| 14 Three Keys | Capture three warp beacons in any order by holding their rings. Open beacons call Terran patrols. Captured ones bring your reserves. Then beat the counterattack. Bonus: take all three within 110 s. |
| 15 Hunt the Sovereign | Cut the shield tenders and chase a flagship that jumps away at two-thirds and one-third health. A wolfpack joins at the last stop, where you have 100 s. Bonus: destroy every tender. |
| 16 Last Light | Hold Lantern Station for two minutes against attacks from every side. Militia and a relief fleet arrive, then you destroy the command carrier. Bonus: stop the breacher tugs. |
| 17 Safe Passage | Captain Voss wants out of the war. Stay close to three cut-off Terran ships to hand over your codes, then escort her carrier, the Meridian, to the gate. The Retribution jams it until destroyed. Bonus: lose no crew. Her escorts join your fleet. |
| 18 Crown of Ashes | Break three pylons to open the Crown Fortress shield, then defeat the last armada. Both sides receive fresh fleets. Bonus: stop the reactor tugs. |
| 19 The Garden | After the war the Syrrith sow Sirius Prime. Nine seed ships come in three groups, and the planet is lost when five land. Then destroy the Lotus that brought them. Bonus: let none land. |
| 20 The Hollow | The Syrrith and the Ozuun fight each other and you, with Captain Voss on your side. Destroy both flagships. Losing one brings reinforcements for the other. Bonus: sink both within 120 s. |
| 21 Four Fleets | Destroy the First Tree or the Last Stone. A battleship guards each, and its station takes a tenth of the damage until it sinks. The other side then leaves, so you choose the ending. Carriers arrive after 34 s and destroyers after 62 s. Bonus: decide it within 150 s. |

Returning mobile allies join the local force through Mission 21. From Mission 13 eight open the
battle and the rest arrive from reserve. Ships still in reserve survive a victory.
Missions with
fleet survival objectives require at least one ally at the end. On victory,
advance with Space or Enter. **R** retries and **M** opens mission selection.

Short scenes open M3, M8, M13, M18, M19 and M21: the exiled fleet, an intercepted quarrel between Kane and Voss,
her doubts after the Apocalypse, both fleets on the evening before the Crown, the return to Sirius Prime,
and the two alien peoples on one channel. Space skips them.

## The Long Night

The endless mode sends waves bought from a growing budget. The Terrans come first. Every fourth wave,
starting with the third, is an Aurean raid. From wave 6 on the Syrrith come before each raid and the
Ozuun after it. A carrier of the same faction leads every fifth wave. Larger hulls appear in later waves.

## Mission grades

The debrief weights friendly survival at 45%, objective integrity at 35% and pace
at 20%. The time bonus falls to zero after 180 s (300 s from M11). In M13–M21 bonus
goals count toward the objective share. In M1–M12 the bonus goal adds 7 points. Victory earns S at 86%, A at 72%, B at 55%,
otherwise C. A defeat receives C. The grade does not affect the saved fleet.

## Score

Your own kills pay 2.5 points per hit point and other kills 0.5. Kills within four seconds of each
other build a chain that raises the payout by 25% per step, up to 3×. Shooting down a round pays 50
points and a pickup 500.

## Difficulty

| Level | Enemy health | Damage to you | Fire rate | Speed | Attackers on you | Your shield recharge | Pickups |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Easy | 1× | 1× | 1× | 1× | 1× | 1× | 1× |
| Normal | 1.1× | 1.25× | 1.05× | 1.03× | 1.3× | 0.85× | 0.9× |
| Hard | 1.2× | 1.5× | 1.1× | 1.06× | 1.6× | 0.7× | 0.75× |
| Nightmare | 1.3× | 1.8× | 1.2× | 1.1× | 2× | 0.55× | 0.6× |

Extra damage applies only to your ship, so your fleet can still hold the large battles.
Tune the levels in the `[Difficulty.<level>]` sections of `SpaceFighterConfig.ini`.

## Open work

**Playtest and balance**

- Dodge the first Twinboom in System’s Edge in each camera. Check whether a safe gap
  is readable without the altitude gauge, then tune climb and return rates.
- Play Missions 1–21 on macOS and Windows. Tune wave pacing, transport speed and
  health in M4 and M7, and the shields of the large stations.
- Give the Aurean raids their own radio lines and a commander, then a place in the campaign.
- Play The Long Night past wave 7 and tune the cost tables in `EndlessMode.cpp`.
- Listen to the transitions of the adaptive score in long battles.

**Ideas from the original Real Space 2**

- Independent timers and turrets for each weapon mount, then a durability pass.
- Station mounts and hangar bays that can be destroyed one by one.
- Planets that can be damaged or defended.
- Scripted waypoints for Missions 7–10.
- A saved high-score table and optional debug commands.
