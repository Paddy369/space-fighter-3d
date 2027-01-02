# Art direction

Ships should look like realistic, high-detail spacecraft that follow their concept art.
A pilot must recognise the faction from above at a glance, and find drives,
weapons and cockpit as the camera moves in. [The fleet sheet](fleet.jpg) shows all
current hulls. The modelling rules are under "Design philosophy" in the
[ship pipeline](ship-pipeline.md#design-philosophy-smooth-skins-hairline-seams).

## All factions

- Big, calm, thin skins with engraved hairline seams. Thick plates with wide gaps
  look like toy blocks.
- Small, low fittings. Dense pipes and machinery sit in joints and trenches.
- Soft tonal paint patches, thin stains and chipped edges. Accents are few.
- Glass shows dim instruments behind slim frames.

## Terran United Fleet

Light grey plating, straight panel breaks and dark mechanical joints. Blue, cream,
rust or olive trim marks each class, with small flags, stencils and warm deck lamps.
Engines burn orange.

## Katuri Empire

Rounded limbs, pods, tanks and claws in saturated scarlet, crimson, orange, violet,
blue and green. Honeycomb seams, faceted colour patches and small amber and green
lamps. Keep the openings between the arms clear at small sizes. Engines burn blue.

## Sky and light

The sky carries the mood of a sector. The key light stays near white and the rim cool, so
both factions keep their own paint colours. Foreground stars of the telescope plates are dimmed in
`DeepSpace.ush`, because their spikes look like hits.

## Syrrith Conclave

Grown, not built: long pointed blades of lacquered green shell that lean on each other
around a glowing heart. Emerald, jade, moss and near-black skins carry seams that flow from
root to tip. Ivory only marks the sharp edges, and every blade is hollow and ribbed
underneath. Openings and overlaps are part of the silhouette, so keep the voids clear.
Hearts, eyes and drives burn spring green. Paint keeps its blue below 1.3 times its red, or the
hull shader reads it as lit ports.

## Ozuun Synod

Split stones that fly as loose pieces. Every hull is a cut mineral (arrowhead, prism, slab,
octahedron, cube) sawn into parts that float apart around violet light. Planes are hard and flat,
with no tubes, windows or round forms. Skins are smoky amethyst, obsidian and pale lilac stone with
fine silver inlay: nested borders, chevrons, meanders and small lit lozenges. Cut faces show raw
crystal. Each ship has one faceted violet lens near its bow, and drives are crystal clusters in
hexagonal or square housings. Violet is the only light. Keep blue below 1.3 times red in every
paint.

## Aurean Dominion

Satin gold armour over black obsidian frames, with bone-white tips and violet crystal. Shapes are
straight and sharp: blades, rings, crescents and stepped pyramids that end in points. Thin raised
inlays outline the larger plates, and panel joints lean. Seams between gold sections are dark bands
with a lit conduit. Engines burn violet. Shots are gold.

## Ships

Starbase 69 and the Fortress have no concept painting. They follow the Citadel and the Outpost.
The Aurean ships have none either. They were designed straight in `blender/<ship>_design.py`, by the rules above.

| Ship | Role | Length | Concept | Shape to preserve |
| --- | --- | ---: | --- | --- |
| Terran Hornet | Assault fighter | 12 m | [image](../images/terrans_renders/Gemini_Generated_Image_b7adfe20cf22d841.jpeg) | Rounded pill body, wide visor, ribbed rust and cream flank pods |
| Terran Petrel | Shuttle | 13 m | [image](../images/terrans_renders/Gemini_Generated_Image_2ec38f06f681ad64.jpeg) | Broad cream cabin, narrow machinery neck, T-shaped stern |
| Terran Kestrel | Interceptor | 14 m | [image](../images/terrans_renders/Gemini_Generated_Image_4219335f8ff011b9.jpeg) | Short pointed nose, half-round cream side armour, dark tail block |
| Terran Dart | Light interceptor | 15 m | [image](../images/terrans_renders/Gemini_Generated_Image_08ee11e589975aea.jpeg) | Needle nose, big canopy, orange engine pods, short swept fins |
| Terran Corsair | Strike fighter | 20 m | [image](../images/terrans_renders/Gemini_Generated_Image_97fe965bd10b3784.jpeg) | Boxy deck between two long blue side rails, domed bow |
| Terran Anvil | Heavy bomber | 22 m | [image](../images/terrans_renders/Gemini_Generated_Image_fe6f1a168458a24d.jpeg) | Flat slab deck with olive trim, domed bow, twin long guns |
| Terran Bulwark | Heavy fighter | 23 m | [image](../images/terrans_renders/Gemini_Generated_Image_dd6af0700566d4ac.jpeg) | Circular armour ring, offset drives, small forward cockpit |
| Terran Twinboom | Heavy laser interceptor | 24 m | [image](../images/terrans_renders/Gemini_Generated_Image_9ca7dd660f22016d.jpeg) | Two long arms with a laser in each, recessed cockpit, four drives |
| Terran Atlas | Transport | 28 m | [image](../images/terrans_renders/Gemini_Generated_Image_13ec8376b2fa9189.jpeg) | Wide rounded cargo hull, deck lamps, copper drives |
| Terran Halberd | Frigate | 58 m | [image](../images/terrans_renders/Gemini_Generated_Image_5b8a06a06db24b23.jpeg) | Tapered prow, swept aft wings, violet shoulder gun pods |
| Terran Lancer | Destroyer | 74 m | [image](../images/terrans_renders/Gemini_Generated_Image_c1abe9fd306232d2.jpeg) | Long ribbed bow, wide midship collar, finned stern |
| Terran Bastion | Capital ship | 128 m | [image](../images/terrans_renders/Gemini_Generated_Image_472b61f82d544ebe.jpeg) | Broad crossbar bow, exposed truss waist, split stern hull |
| Terran Haven | Fleet carrier | 136 m | [image](../images/terrans_renders/Gemini_Generated_Image_9da9108c9ab7d5e9.jpeg) | C-shaped deck curving around a flagged launch barrel |
| Terran Outpost | Orbital outpost | 155 m | [image](../images/terrans_renders/Gemini_Generated_Image_a29f8d60a2c81e28.jpeg) | Round armoured station with radial docking arms |
| Terran Fortress | Orbital starbase | 210 m | none | Tiered dome ringed by gun platforms and hangar arms |
| Katuri Mite | Scout interceptor | 12 m | [image](../images/alien_renders/Gemini_Generated_Image_59f6a0225f1d45f8.jpeg) | Scarlet barrel body, top hatch, teal crescent wings, wide visor |
| Katuri Nymph | Courier | 13 m | [image](../images/alien_renders/Gemini_Generated_Image_82e526aafaf968c8.jpeg) | Green pod, violet canopy, blue crescent side shells, antennae |
| Katuri Wasp | Rammer | 15 m | [image](../images/alien_renders/Gemini_Generated_Image_7b6dc913f61040bb.jpeg) | Green glass-nosed head, crimson body, gold forward pincers |
| Katuri Vesper | Pilot fighter | 16 m | [image](../images/alien_renders/Gemini_Generated_Image_42080d34cd80ec4e.jpeg) | Orange fork with crimson points around a teal pod, four drives |
| Katuri Scarab | Light fighter | 17 m | [image](../images/alien_renders/Gemini_Generated_Image_b45f07f3629d9fc1.jpeg) | Two heavy scarlet lobes around a faceted cockpit |
| Katuri Talon | Heavy striker | 24 m | [image](../images/alien_renders/Gemini_Generated_Image_328ea33787044f31.jpeg) | Scarlet V-wing with ribbed gold trays and a tube fuselage |
| Katuri Sickle | Heavy fighter | 25 m | [image](../images/alien_renders/Gemini_Generated_Image_55e3487f7d978a86.jpeg) | Teal turret disc, twin guns, two open scarlet arcs |
| Katuri Manta | Battleship | 81 m | [image](../images/alien_renders/Gemini_Generated_Image_be8a08c45dc91614.jpeg) | Wide scarlet wings, long neck, ball head with two teal pods |
| Katuri Nautilus | Cruiser | 88 m | [image](../images/alien_renders/Gemini_Generated_Image_ed326be238e58a13.jpeg) | Crimson whale body, orange tail limbs, teal fins, red drive blocks |
| Katuri Calyx | Escort carrier | 96 m | [image](../images/alien_renders/Gemini_Generated_Image_907c5659a3d4a391.jpeg) | Red spine with violet crescents, one pair of green clamped tanks |
| Katuri Citadel | Orbital defender | 140 m | [image](../images/alien_renders/Gemini_Generated_Image_89bd88b8ff5c1abe.jpeg) | Violet dome with lens eyes, two long lamp-lined claws |
| Katuri Chrysalis | Carrier | 146 m | [image](../images/alien_renders/Gemini_Generated_Image_289a86730eceb344.jpeg) | Orange and crimson halves, four red clamped tanks |
| Katuri Starbase 69 | Orbital starbase | 195 m | none | Ribbed violet and crimson shell, caged light dome, four claws |
| Syrrith Thorn | Scout interceptor | 11 m | [image](../images/syrrith_renders/thorn.jpeg) | Needle of two blades through an open hoop of two scythes, heart behind the hoop |
| Syrrith Thistle | Light fighter | 16 m | [image](../images/syrrith_renders/thistle.jpeg) | Two upright pincers that nearly meet, heart at their root, burst of swept barbs |
| Syrrith Foxglove | Torpedo bomber | 21 m | [image](../images/syrrith_renders/foxglove.jpeg) | Three stacked petal pairs opening like a bell around five torpedo spines, freckled moss petals |
| Syrrith Briar | Heavy lancer | 25 m | [image](../images/syrrith_renders/briar.jpeg) | Two split canes crossing in an X around the heart, ivory prickles, beam thorn on both front tips |
| Syrrith Samara | Transport | 30 m | [image](../images/syrrith_renders/samara.jpeg) | Winged seed: slim ivory body, two broad veined keys, ridged cargo seeds on a stalk in the gaps |
| Syrrith Willow | Frigate | 62 m | [image](../images/syrrith_renders/willow.jpeg) | Slim leaf split down the middle, the heart afloat in the gap, long thin fronds trailing aft |
| Syrrith Yew | Destroyer | 84 m | [image](../images/syrrith_renders/yew.jpeg) | Long spear, two sabre blades closing around a spinal beam needle in the void, shaft fletched with needles |
| Syrrith Hemlock | Battleship | 118 m | [image](../images/syrrith_renders/hemlock.jpeg) | Three pairs of scythes stepping forward along twin ivory rails, three hearts in a row between them |
| Syrrith Lotus | Carrier | 150 m | [image](../images/syrrith_renders/lotus.jpeg) | Open flower, two petal rings around one big void and heart, lit launch slots between the outer petals |
| Syrrith Banyan | Orbital starbase | 190 m | [image](../images/syrrith_renders/banyan.jpeg) | Crown of eight flared trunks around one great heart, split arms with open docking voids, hanging roots |
| Ozuun Flint | Scout interceptor | 10 m | [image](../images/ozuun_renders/flint.jpeg) | Thin arrowhead split lengthwise, two slanted cuts, free black shards |
| Ozuun Beryl | Light fighter | 15 m | [image](../images/ozuun_renders/beryl.jpeg) | Pale hexagonal prism cut twice, two detached amethyst wedges |
| Ozuun Jasper | Torpedo bomber | 22 m | [image](../images/ozuun_renders/jasper.jpeg) | Broad trapezoid sawn into five slabs, pale torpedo prisms in the crystal cuts |
| Ozuun Garnet | Heavy lancer | 26 m | [image](../images/ozuun_renders/garnet.jpeg) | Black octahedron in eight pieces between two long beam obelisks |
| Ozuun Galena | Transport | 32 m | [image](../images/ozuun_renders/galena.jpeg) | Stepped cross of cubes, bow cube turned to a point, light in the gaps |
| Ozuun Obsidian | Frigate | 60 m | [image](../images/ozuun_renders/obsidian.jpeg) | Black spear point, four knapped flakes per side on a lit spine, rows of loose teeth |
| Ozuun Basalt | Destroyer | 90 m | [image](../images/ozuun_renders/basalt.jpeg) | Bundle of stepped hexagonal columns, three pale prongs round a beam at the bow |
| Ozuun Onyx | Battleship | 124 m | [image](../images/ozuun_renders/onyx.jpeg) | Near-black diamond split by a violet cross, four floating corner wedges, stepped crown |
| Ozuun Geode | Carrier | 152 m | [image](../images/ozuun_renders/geode.jpeg) | Dark faceted shell cracked open at the bow, bright crystal cavern with hexagonal pads |
| Ozuun Monolith | Orbital starbase | 200 m | [image](../images/ozuun_renders/monolith.jpeg) | Split obelisk on an eight-pointed terraced star, one broken ring of twelve slabs with docking cuts |
| Aurean Glint | Scout interceptor | 12 m | none | Kite hull whose nose splits into two tines around a beam rod |
| Aurean Shard | Light fighter | 15 m | none | Dagger body between two detached, forward-swept wing blades |
| Aurean Lumen | Courier | 16 m | none | Large violet crystal caged by four gold ribs |
| Aurean Halo | Strike fighter | 20 m | none | Long dagger through a flat ring on four dark spokes |
| Aurean Scepter | Lance bomber | 26 m | none | One long cannon with three claws around a crystal, two nacelles |
| Aurean Eclipse | Heavy fighter | 27 m | none | Crescent with its horns forward around a dark, violet-rimmed disc |
| Aurean Obelisk | Frigate | 64 m | none | Fallen four-sided monolith with a pyramid bow and tall stern fins |
| Aurean Corona | Cruiser | 86 m | none | Crystal dome that throws a sunburst of gold and black blades |
| Aurean Zenith | Battleship | 124 m | none | Stepped pyramid on an arrowhead hull with a split bow |
| Aurean Solstice | Carrier | 148 m | none | Two nested crescents around a spine, four hangar houses |
| Aurean Helios | Orbital starbase | 200 m | none | Stepped round palace under a crystal sun, eight-spoke ring |

## Review a design

1. Compare the `concept` shot with the concept image side by side.
2. Read the overhead silhouette at roughly 96 pixels.
3. Check both three-quarter angles, the belly and the rear for gaps and flat areas.
4. Look down the weapon axes. Keep gun exits and engine trails clear of armour.
5. Judge it in Unreal at both detail levels beside another ship.
