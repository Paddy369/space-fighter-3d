# Third-Party Media Asset Credits

The game ships with edited media in Unreal packages. The original source files are cached under `build/downloads` for offline authoring.

## Planet and sky imagery

### James Webb Space Telescope

The following observations were resampled, projected by viewing angle, feathered
and colour graded for the ten mission skies. Used under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
via [ESA/Webb](https://esawebb.org/copyright/).

| Observation | Credit |
| --- | --- |
| [Cosmic Cliffs in the Carina Nebula](https://esawebb.org/images/weic2205a/) | NASA, ESA, CSA, and STScI |
| [Tarantula Nebula](https://esawebb.org/images/weic2212a/) | NASA, ESA, CSA, and STScI |
| [Serpens Nebula](https://esawebb.org/images/weic2415a/) | NASA, ESA, CSA, STScI, K. Pontoppidan (NASA’s Jet Propulsion Laboratory), J. Green (Space Telescope Science Institute) |
| [NGC 346](https://esawebb.org/images/weic2301d/) | NASA, ESA, CSA, STScI, A. Pagan (STScI) |
| [NGC 604](https://esawebb.org/images/weic2407e/) | NASA, ESA, CSA, STScI |
| [Pillars of Creation](https://esawebb.org/images/pillarsofcreation_composite/) | NASA, ESA, CSA, STScI, J. DePasquale (STScI), A. Pagan (STScI), A. M. Koekemoer (STScI) |

### Planetary maps and elevation

- [Solar System Scope](https://www.solarsystemscope.com/textures/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), via Wikimedia Commons. Earth, clouds, Mars, Saturn, rings, Jupiter, Venus atmosphere and Milky Way. Rescaled and graded for the game, including fictional weather, seas, terrain and gas giant bands.
- [CGI Moon Kit](https://svs.gsfc.nasa.gov/4720/), NASA Goddard Space Flight Center, Scientific Visualization Studio, Ernie Wright. Lunar Reconnaissance Orbiter Camera (NASA/GSFC/Arizona State University) and Lunar Orbiter Laser Altimeter (NASA/GSFC/MIT). Lunar albedo, surface slopes and fictional flooded terrain.
- [Mars Global Surveyor MOLA MEGDR](https://pds-geosciences.wustl.edu/missions/mgs/megdr.html), NASA/GSFC, NASA Planetary Data System, Geosciences Node. The 16 samples/degree topography grid supplies surface slopes and fictional coastlines.
- [Blue Marble topography](https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/topography-bathymetry-maps/), Jesse Allen, NASA Earth Observatory using GEBCO data produced by the British Oceanographic Data Centre. Converted to a terrain normal map.
- [Black Marble 2016](https://science.nasa.gov/earth/earth-observatory/earth-at-night/maps/), NASA Earth Observatory, Suomi NPP VIIRS. The grayscale map controls night-side emission.

Source addresses, filenames and exact file checksums are in `tools/fetch_media_assets.py`.

## Ship and station surfaces

The following LivePBR packs include a [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)
dedication. The hull material projects their base colour, surface normals and
roughness onto the original ship geometry. Two packs also supply light masks.

- [Orbital White Cleanroom Bulkhead Panels](https://livepbr.com/textures/orbital-white-cleanroom-bulkhead-panels/) for Terran armour and docking decks.
- [Gunmetal Cyan Louver Vent Grille](https://livepbr.com/textures/scifi-gunmetal-cyan-louver-vent-grille/) for dark machinery, engine housings and vent lights.
- [Cyber Graphite Cyan Hex Armor](https://livepbr.com/textures/scifi-cyber-graphite-cyan-hex-armor/) for the Katuri starbase’s layered shell.

## Flight and combat audio

The adaptive score consists of three original 32-second stereo loops,
`Music_Calm`, `Music_Skirmish`, `Music_Armada` and `Music_Boss`. The synthesis in
`tools/master_audio.py` plays one 16-bar chord progression and combines oscillators, seeded percussion and the
CC0 `space/loop_ambient_01` texture from the library below. The same script
masters the cockpit feedback, launch, charge and cooldown effects.

The sustained four-second Twinboom discharge was generated with OpenAI Sound. The trimmed,
level-adjusted mono master is in `art/audio/SFX_TwinLaser.wav`. Both barrels
share one cue per burn.

[Discovery STS-131 launch and STS-132 landing gear](https://www.nasa.gov/historical-sounds/)
courtesy of NASA. Short excerpts give the engines, boost, rockets and destruction
effects their mechanical attack, airflow and low rumble. See [NASA media
guidelines](https://www.nasa.gov/nasa-brand-center/images-and-media/). No
endorsement is implied.

### Radio voices and faces

The radio lines are synthetic speech from [Kokoro v1.0](https://huggingface.co/hexgrad/Kokoro-82M)
(Apache 2.0), run locally through [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx) (MIT).
`tools/build_comms.py` adds the radio sound. No real person was recorded or imitated. The five
faces are original models from `blender/comms_portraits.py`.

### Freesound

The following effects are [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).
The high-quality MP3 previews were cut, pitched, filtered, mixed and mastered
at 48 kHz. Each take and edit point is specified in `tools/master_audio.py`.

| Source | Contributor | Used for |
| --- | --- | --- |
| [BLASTER (multiple)](https://freesound.org/people/C3Sabertooth/sounds/480872/) | C3Sabertooth | Primary cannon, ion, salvo and seeker |
| [Shotgun Shots](https://freesound.org/people/qubodup/sounds/184418/) | qubodup | Three cannon attacks and rocket launch |
| [ScifiHeavyBlasterShot](https://freesound.org/people/SuperPhat/sounds/531861/) | SuperPhat | Ion, salvo and detonation |
| [Railgun X](https://freesound.org/people/steaq/sounds/699655/) | steaq | Beam, ion and shield resonance |
| [SciFi Gun – Mega Charge Cannon](https://freesound.org/people/dpren/sounds/440147/) | dpren | Beam and twin salvo |
| [Blaster 01](https://freesound.org/people/NHumphrey/sounds/204433/) | NHumphrey | Light fighter pulse |
| [Hard Whoosh and Impact Sci fi](https://freesound.org/people/doudar41/sounds/728521/) | doudar41 | Shield impacts and collapse |
| [Whoosh Passby Spaceship SciFi Long Stereo](https://freesound.org/people/Nox_Sound/sounds/623014/) | Nox_Sound | Rift and explosion tails |
| [CP Sci-Fi Ship Pass 02](https://freesound.org/people/stewdio2003/sounds/238371/) | stewdio2003 | Seeker, near miss and boost |

### CC0 sound libraries

- Kenney [Sci-Fi Sounds](https://kenney.nl/assets/sci-fi-sounds) and [Impact Sounds](https://kenney.nl/assets/impact-sounds), via [GeorgeQLe’s mirror with licenses](https://github.com/GeorgeQLe/assets-sfx-combat/tree/9662dc1bed3b06ae753045915f9accfac044c7ce), provide thrusters, drive loops, lasers, metal, explosions and force fields.
- Kenney [Digital Sound Effects](https://opengameart.org/content/63-digital-sound-effects-lasers-phasers-space-etc) provide chimes, pickups and instrument sounds.
- rubberduck [50 CC0 Sci-Fi SFX](https://opengameart.org/content/50-cc0-sci-fi-sfx), [25 CC0 Bang / Firework SFX](https://opengameart.org/content/25-cc0-bang-firework-sfx) and [100 CC0 SFX](https://opengameart.org/content/100-cc0-sfx) provide cannon reports, rocket, teleport, beeps, switches, ambient loop, glass, hull strikes and debris.
- [Space Ship Shield Sounds](https://opengameart.org/content/space-ship-shield-sounds) provide impact resonance.

## Flight instruments and captions

- [Chakra Petch Bold](https://github.com/google/fonts/tree/main/ofl/chakrapetch), by Cadson Demak. Copyright 2018 The Chakra Petch Project Authors. [SIL Open Font License 1.1](https://raw.githubusercontent.com/google/fonts/main/ofl/chakrapetch/OFL.txt).
- [Barlow Semi Condensed SemiBold](https://github.com/google/fonts/tree/main/ofl/barlowsemicondensed), by Jeremy Tribby. Copyright 2017 The Barlow Project Authors. [SIL Open Font License 1.1](https://raw.githubusercontent.com/google/fonts/main/ofl/barlowsemicondensed/OFL.txt).

The unmodified fonts and their license texts are bundled in the game's Content/Fonts folder.
