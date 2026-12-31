# Third-Party Media Asset Credits

All visual and audio assets downloaded for the SpaceFighter audiovisual overhaul are licensed under **CC0 1.0 (Public Domain)**, **CC BY 4.0**, or **NASA Public Domain**.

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

## Sound Effects (CC0 1.0 Universal — Public Domain)
All sound packs were downloaded from OpenGameArt.org under **CC0 1.0**, trimmed, layered, EQ'd, and loudness-normalized via `ffmpeg` (`tools/master_audio.py`):
- **Space Sound Effects (`SpaceSFX1.zip`)** — lasers, explosions, warpout, message alert — https://opengameart.org/content/space-sound-effects
- **50 CC0 Sci-Fi SFX (`sci-fi-sfx.zip`)** by *rubberduck* — shoots, rocket, explosions, teleports, ambient loop — https://opengameart.org/content/50-cc0-sci-fi-sfx
- **60 CC0 Sci-Fi SFX (`60-sci-fi-sfx_0.zip`)** by *rubberduck* — https://opengameart.org/content/60-cc0-sci-fi-sfx
- **63 Digital Sound Effects (`Digital_SFX_Set.zip`)** by *Kenney* — lasers, phasers, zaps, powerUps, phaseJump, chimes — https://opengameart.org/content/63-digital-sound-effects-lasers-phasers-space-etc
- **Space Ship Shield Sounds (`space ship shield sounds.zip`)** — shield impact energy burst — https://opengameart.org/content/space-ship-shield-sounds
- **25 CC0 Bang / Firework SFX (`25-CC0-bang-sfx.zip`)** by *rubberduck* — heavy cannons, shots, bangs — https://opengameart.org/content/25-cc0-bang-firework-sfx
- **100 CC0 SFX (`100-CC0-SFX_0.zip`)** by *rubberduck* — metallic impacts, hits, switches — https://opengameart.org/content/100-cc0-sfx
