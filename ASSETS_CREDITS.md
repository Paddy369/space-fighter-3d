# Third-Party Media Asset Credits

The game ships with edited media in Unreal packages. The original source files are cached under `build/downloads` for offline authoring.

## Planetary & Skybox Imagery
- **Solar System Scope** — Equirectangular planetary, cloud, night-light, ring, lunar, and 8K Milky Way starfield textures (sourced via Wikimedia Commons mirror):
  - `earth_daymap.jpg`, `earth_clouds.jpg`, `earth_nightmap.jpg`, `mars.jpg`, `saturn.jpg`, `saturn_ring_alpha.png`, `moon.jpg`, `jupiter.jpg`, `venus_atmosphere.jpg`, `stars_milky_way.jpg`
  - **License:** [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/)
  - **Source:** https://www.solarsystemscope.com/textures/
  - **Modifications:** Resized to 4K/2K, color-graded for in-engine contrast, derived alien worlds (`T_SiriusPrime_Color`, `T_Tarymar_Color`, `T_Centauri_Color`), Sobel relief normal maps, and composited nebula skyboxes.
- **NASA / ESA / JWST / Hubble / WISE Imagery** — Deep-space nebula photography (sourced via `images-api.nasa.gov`):
  - Carina Nebula JWST (`carina_nebula`), Mystic Mountain Hubble (`GSFC_20171208_Archive_e002058`), Rosette Nebula (`PIA09266`), Eagle Nebula WISE (`PIA25433`), Orion Nebula (`PIA04227`), Helix Nebula (`PIA09178`), Lagoon Nebula (`GSFC_20171208_Archive_e001955`), Crab Nebula (`PIA03606`)
  - **License:** Public Domain (NASA Image and Media Usage Guidelines)
  - **Source:** https://images.nasa.gov/
  - **Modifications:** Seamlessly feathered, color-graded, and composited into 5 equirectangular sector skyboxes and `T_NebulaWisp`.

## Flight and combat audio

[Discovery STS-131 launch and STS-132 landing gear](https://www.nasa.gov/historical-sounds/)
courtesy of NASA. Short excerpts give the engines, boost, rockets and destruction
effects their mechanical attack, airflow and low rumble. See [NASA media
guidelines](https://www.nasa.gov/nasa-brand-center/images-and-media/). No
endorsement is implied.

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
