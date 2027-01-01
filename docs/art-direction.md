# Art direction

A pilot should recognise a faction at a glance from above, and be able to
identify drives, weapons and the command section as the camera moves in.
The silhouettes come first. All lengths, vertical profiles, names, markings and
construction details are new design decisions.

Terran surfaces are smooth, thin skins with engraved hairline seams, small
fittings and soft wear, as painted in `images/terrans_renders/`. Thick plates with
wide gaps read as toy blocks. The full rules are under "Design philosophy" in
`docs/ai-blender-pipeline.md`.

## Reference notes

The adjacent `../Real-Space` checkout at `987c72b` contains two atlases. In
`src/gameapp.java`, the calls following each image load associate a sprite
group with an atlas location. Match the group to the `initialize` call in
`src/oSpaceship.java` to find the ship ID. The signs in `thrustors.I` put the
drives on the left. The firing offsets and the story in `src/gamemission.java`
help distinguish the hulls and sides.

Use the coordinates below to find a reference again. They are top-left
pixel offsets in each sheet, with the bow facing right. The design names
are local to this project.

| Ship | Role | ID / group | Atlas x, y | Shape to preserve |
| --- | --- | --- | --- | --- |
| Terran Hornet | Assault fighter | 203 / n | 12, 159 | Stubby pill body with ribbed flank pods and wide visor |
| Terran Petrel | Shuttle | 200 / k | 4, 55 | Broad forward cabin, narrow boom and T-stern crossbar |
| Terran Kestrel | Interceptor | 202 / m | 7, 123 | Short fins and a narrow, pointed nose |
| Terran Dart | Light interceptor | 201 / l | 5, 91 | Needle nose with oversized aft thruster pod |
| Terran Corsair | Strike fighter | 212 / q | 47, 148 | Square-shouldered flank rail-pods and four drives |
| Terran Anvil | Heavy bomber | 211 / p | 47, 96 | Wide slab hull with curved bow dome and triple drives |
| Terran Bulwark | Heavy fighter | 213 / r | 95, 8 | Circular armour with two exposed drives |
| Terran Twinboom | Heavy laser interceptor | Original | Terran concept manifest | Two broad rectangular arms, recessed cockpit, four stern drives and a forward laser on each arm |
| Terran Atlas | Transport | 210 / o | 44, 55 | Rounded boxy cargo hull with twin stern drives |
| Terran Halberd | Frigate | 221 / u | 150, 125 | Tapered prow, swept aft wings and shoulder gun pods |
| Terran Lancer | Destroyer | 220 / t | 152, 10 | Long tapered bow and wide midship collar |
| Terran Bastion | Capital ship | 222 / v | 8, 192 | Armoured crossbar ahead of a narrow waist |
| Terran Haven | Fleet carrier | 223 / w | 390, 169 | Wide C-shaped bow curving around open stern launch deck |
| Terran Outpost | Orbital outpost | 230 / II | 244, 136 | Heavy octagonal armoured station with radial docking arms and central beacon core |
| Terran Earth Starbase (Fortress) | Colossal starbase | 231 / JI | 244, 210 | Massive multi-tiered domed fortress ringed by heavy gun bastions and hangar decks |
| Katuri Mite | Scout interceptor | 101 / V | 16, 98 | Compact ovoid core with swept indigo crescent wings |
| Katuri Nymph | Courier | 100 / U | 7, 60 | Bulbous pod with luminous dorsal dome and swept fins |
| Katuri Wasp | Rammer | 103 / X | 10, 178 | Glowing warhead bulb with diverging forward lances |
| Katuri Vesper | Pilot fighter | 150 / Y | 53, 54 | Fork around a luminous central eye |
| Katuri Scarab | Light fighter | 102 / W | 11, 136 | Muscular twin mandibles framing open nose notch |
| Katuri Talon | Heavy striker | 112 / z | 57, 151 | Swept-back V-wing delta blades with elongated beak |
| Katuri Sickle | Heavy fighter | 111 / i | 55, 105 | Two curved limbs around open space |
| Katuri Manta | Battleship | 120 / c | 108, 47 | Wide swept shoulders feeding a small forward head |
| Katuri Nautilus | Cruiser | 121 / b | 111, 159 | Twin tail limbs, lateral turrets and bulbous head |
| Katuri Calyx | Escort carrier | 122 / d | 233, 6 | Ribbed spine with one oversized pair of launch pods |
| Katuri Citadel | Orbital defender | 130 / j | 322, 5 | Ringed carapace bastion with swept crescent arms and gold-banded command core |
| Katuri Chrysalis | Carrier | 123 / f | 228, 117 | Two ribbed swells along one spine |
| Katuri Starbase 69 | Colossal starbase | 131 / h | 322, 118 | Vast organic carapace starbase with four sweeping armoured claws and central cyan core |

The reference is optional and read-only. Its `LICENSE` and `doc/license.txt`
describe different terms. Keep the Java, sprites and audio outside this
project. Build the designs from original geometry and colours.

## Terran United Fleet · ships1.gif

Use cold silver plating, graphite joints, straight panel breaks and small
yellow service marks. Group mechanical detail into dark bands between large,
calm plates. Let exposed nozzles, armour steps and paired equipment carry
the design into the side and rear views. Keep the centreline easy to read.

## Katuri · ships2.gif

Grow the body in overlapping vermilion and carmine shells. Taper limbs to
hooks. Use contrasting blue-green sensory organs and blue or violet joints,
with warm ridges following the curves. Maintain clean openings between
the arms at small screen sizes. The belly should have its own silhouette.

## Review a new design

1. Read the overhead silhouette in greyscale at roughly 96 pixels.
2. Check both three-quarter angles and the belly for flat profiles or gaps.
3. Look down the weapon axes. Keep gun exits and engine trails clear of armour.
4. Compare at true scale beside another hull before adjusting the camera.
