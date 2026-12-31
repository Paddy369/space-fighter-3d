"""Download real CC0 / CC BY 4.0 / Public Domain space imagery and SFX packs,
then extract SFX archives into build/downloads/sfx_extracted/ for curation."""

from hashlib import sha256
from pathlib import Path
import sys
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DL_DIR = ROOT / "build" / "downloads"
PLANET_DIR = DL_DIR / "planets"
NEBULA_DIR = DL_DIR / "nebulae"
HULL_DIR = DL_DIR / "hulls"
SFX_ZIP_DIR = DL_DIR / "sfx_zips"
SFX_EXT_DIR = DL_DIR / "sfx_extracted"

UA = {"User-Agent": "SpaceFighter3DAssetTool/1.0 (https://github.com/Paddy369/space-fighter-3d)"}

# Use the exact source grids, projections and exposures used to author the shipped assets.
PLANETS = {
    "earth_daymap.jpg": (
        "https://upload.wikimedia.org/wikipedia/commons/0/04/Solarsystemscope_texture_8k_earth_daymap.jpg",
        "88ab060b6e7d241cfc590c69f528fab2b3247b738d40124cb590999a6fe44abc",
    ),
    "earth_clouds.jpg": (
        "https://upload.wikimedia.org/wikipedia/commons/7/7a/Solarsystemscope_texture_8k_earth_clouds.jpg",
        "c792eca228989d36ebb45d3ea6ff1198be5e21a25d70d2fbcb2124ffd14ba7f5",
    ),
    "mars.jpg": (
        "https://upload.wikimedia.org/wikipedia/commons/7/70/Solarsystemscope_texture_8k_mars.jpg",
        "4cc52149924abc6ae507d63032f994e1d42a55cb82c09e002d1a567ff66c23ee",
    ),
    "saturn.jpg": (
        "https://upload.wikimedia.org/wikipedia/commons/1/1e/Solarsystemscope_texture_8k_saturn.jpg",
        "0d39a4a490c87c3edabe00a3881a29bb3418364178c79c534fe0986e97e09853",
    ),
    "saturn_ring_alpha.png": (
        "https://upload.wikimedia.org/wikipedia/commons/2/29/Solarsystemscope_texture_8k_saturn_ring_alpha.png",
        "f1f826933c9ff87d64ecf0518d6256b8ed990b003722794f67e96e3d2b876ae4",
    ),
    "jupiter.jpg": (
        "https://upload.wikimedia.org/wikipedia/commons/b/be/Solarsystemscope_texture_2k_jupiter.jpg",
        "b0f04d005350252636b0e3396fc592548cbd9e9126b269d32d5c6abd4b0e4f2b",
    ),
    "venus_atmosphere.jpg": (
        "https://upload.wikimedia.org/wikipedia/commons/6/63/Solarsystemscope_texture_2k_venus_atmosphere.jpg",
        "225012ad4911730605c4e189ca2a3bf674fce50cc48aab4102b936b47d6991ac",
    ),
    "stars_milky_way.jpg": (
        "https://upload.wikimedia.org/wikipedia/commons/8/85/Solarsystemscope_texture_8k_stars_milky_way.jpg",
        "1fd005ddd6d53364cc5106e0121b83fd3bca236b1503f6b51f5501d9d51eafaf",
    ),
    "BlackMarble_2016_3km_gray.jpg": (
        "https://assets.science.nasa.gov/content/dam/science/esd/eo/images/imagerecords/144000/144897/BlackMarble_2016_3km_gray.jpg",
        "3fbc8aae3529dc1ebfcf3aa9361bd3dfc11d19950a6af6d8ed2df61bd8b0134d",
    ),
    "gebco_08_rev_elev_5400x2700.tif": (
        "https://assets.science.nasa.gov/content/dam/science/esd/eo/images/bmng/topography/gebco_08_rev_elev_5400x2700.tif",
        "1a4d9f6774d80b19eb0c37efd8fb3b9a36a974417c24a52e559c6645accb5965",
    ),
    "lroc_color_16bit_srgb_4k.tif": (
        "https://assets.science.nasa.gov/content/dam/science/cds/svs/a000000/a004700/a004720/lroc_color_16bit_srgb_4k.tif",
        "9731fa8af425b6c2f88f277ecca82bf8c603f3743894f64ed7b25c5bfefa22ff",
    ),
    "ldem_16_uint.tif": (
        "https://assets.science.nasa.gov/content/dam/science/cds/svs/a000000/a004700/a004720/ldem_16_uint.tif",
        "45a2b32d56e81ed30db07fead8abc842b249b6511219d9ca2c53f81bc2dc5d62",
    ),
    "megt90n000eb.img": (
        "https://pds-geosciences.wustl.edu/mgs/urn-nasa-pds-mgs_mola_topography_derived/meg016/megt90n000eb.img",
        "d18d9b9ab8c5516d02e157dd2cde0f1d0d160c21940e953ba22391269a545e7b",
    ),
}
NEBULAE = {
    "weic2205a.jpg": (
        "https://cdn.esawebb.org/archives/images/large/weic2205a.jpg",
        "99771479d4d83f439c95792b54069e7fd368f416c021346b1aa85058b3ca4d79",
    ),
    "weic2212a.jpg": (
        "https://cdn.esawebb.org/archives/images/large/weic2212a.jpg",
        "c4b11e8494ee968d6daf3dfaced564bf347ba327e135f5fd2a06673597877ecf",
    ),
    "weic2415a.jpg": (
        "https://cdn.esawebb.org/archives/images/large/weic2415a.jpg",
        "0021776e36dfb675601ae460db88398a847d889f6f4cd5f8d831899849667516",
    ),
    "weic2301d.jpg": (
        "https://cdn.esawebb.org/archives/images/large/weic2301d.jpg",
        "0d8d85df1e5a66d4c00e770eb3c8ea6b9d0e9eb1facd115c9b5aa47a39e6d7a0",
    ),
    "weic2407e.jpg": (
        "https://cdn.esawebb.org/archives/images/large/weic2407e.jpg",
        "651738fa72e6a3ba5f382baeaf37377a869fdf2e1e398e4c04a1f4e884ba9fca",
    ),
    "pillarsofcreation_composite.jpg": (
        "https://cdn.esawebb.org/archives/images/large/pillarsofcreation_composite.jpg",
        "83a400c37a512fcaafac65891660d6992b738d240ffa9e0f5fd28003d9086c81",
    ),
}

# Pin exactly the takes used by master_audio.py, including the original license files.
KENNEY_REV = "9662dc1bed3b06ae753045915f9accfac044c7ce"
OGA = "https://opengameart.org/sites/default/files"
NASA_RECORDINGS = "https://www.nasa.gov/wp-content/uploads/2015/01"
SOUND_PACKS = {
    "kenney_combat.zip": (f"https://codeload.github.com/GeorgeQLe/assets-sfx-combat/zip/{KENNEY_REV}",
                          "7fd99abc1907915d8b690b952f330562a8f69a9bb19b764637952e71d6d78d4a"),
    "sci-fi-sfx.zip": (f"{OGA}/sci-fi-sfx.zip",
                       "7824c08e54b5b68d6c70ced9d8fe9e47f86ce19c1d8d47d093e1dc1b579f78ec"),
    "Digital_SFX_Set.zip": (f"{OGA}/Digital_SFX_Set.zip",
                            "022f0f4b73da55989567fe2b373c8af89d74f5d015257e293cab497ca606d063"),
    "space_shield_sounds.zip": (f"{OGA}/space%20shield%20sounds.zip",
                                "3d59c0dafd6934486b9d4ce1c9c6d39b96222609adc559a9409376f2d31c1385"),
    "25-CC0-bang-sfx.zip": (f"{OGA}/25-CC0-bang-sfx.zip",
                            "c0c9ecc11e2dc0d190f0cced755569858234b8528286bc83becb6314c663407f"),
    "100-CC0-SFX_0.zip": (f"{OGA}/100-CC0-SFX_0.zip",
                          "a5c135878c132f1c59cca54e60061c296cd0ac27ad031ca2c41b8cd5cab3c706"),
}
RECORDINGS = {
    "blaster.mp3": ("https://cdn.freesound.org/previews/480/480872_4559208-hq.mp3",
                     "610570a5296805cfc7f2c590b8d5c37fb2dd78422bcaf14b8f7d6d539f1057fa"),
    "heavy.mp3": ("https://cdn.freesound.org/previews/531/531861_7542558-hq.mp3",
                   "bcd80c8f372c85beee3be43b8409a1f13a2fdcc23b88eed285fc1d2dbb96e786"),
    "rail.mp3": ("https://cdn.freesound.org/previews/699/699655_1474204-hq.mp3",
                  "3cee5a1a7971e4948c3367dc27125afe2c577791e6177af67eb18d022db0266b"),
    "megacannon.mp3": ("https://cdn.freesound.org/previews/440/440147_3667999-hq.mp3",
                        "8d199d29acc9d3a7ec606563e079ad0b0f7c52de88b017b14040e5ad8fbd3ff3"),
    "impact.mp3": ("https://cdn.freesound.org/previews/728/728521_2393492-hq.mp3",
                    "4989e28c71c7655b77eab19f528ecdb306b74f3e5c84ac0e2bde4ac4e97c6f89"),
    "rumble.mp3": ("https://cdn.freesound.org/previews/623/623014_9250976-hq.mp3",
                    "e86548b0d234fd5a86553e9ba33e0bf65970b9aca784e07af7fc04c4d91385c9"),
    "ship_pass.mp3": ("https://cdn.freesound.org/previews/238/238371_2874391-hq.mp3",
                       "a24cfb8ff1cf303ed00c7292234b07dccf1aa1d5fbd596be6258440b537a04d0"),
    "plasma.mp3": ("https://cdn.freesound.org/previews/204/204433_3430035-hq.mp3",
                    "fb8f3e2e16554ce558a4bbc15f69561b78622d6d77de10134fd1dbcf548758c1"),
    "launch.mp3": (f"{NASA_RECORDINGS}/590189main_ringtone_131_launchNats.mp3",
                   "a08ebbedfd34d1d97c941831bd461f8790912cd2c33cabdb662a888e914d4ae7"),
    "gear.mp3": (f"{NASA_RECORDINGS}/590327main_ringtone_landingGearDrop.mp3",
                 "ffd493f31f859d4e33cf9b481fdeb4dadc08e98631b26841fff5925d663d29d2"),
    "qubodup.mp3": ("https://cdn.freesound.org/previews/184/184418_71257-hq.mp3",
                    "e8c6f22efa64fc527c200b9cf08ab127703be29491cce3dd38148bfc4800acb5"),
}


def http_get_bytes(url: str, timeout: int = 45) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = resp.read()
        ctype = (resp.headers.get("Content-Type") or "").lower()
        if "text/html" in ctype and not url.endswith(".html"):
            raise RuntimeError(f"Unexpected HTML response from {url} (status {resp.status})")
        return data


def fetch_pinned(dest, url, digest):
    if dest.is_file() and sha256(dest.read_bytes()).hexdigest() == digest:
        print(f"  [cached] {dest.name}")
        return
    print(f"  [get] {url}")
    data = http_get_bytes(url, timeout=150)
    if sha256(data).hexdigest() != digest:
        raise RuntimeError(f"Unexpected contents for {dest.name} from {url}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)


def fetch_sfx():
    for name, (url, digest) in RECORDINGS.items():
        fetch_pinned(SFX_EXT_DIR / "field" / name, url, digest)
    for name, (url, digest) in SOUND_PACKS.items():
        zpath = SFX_ZIP_DIR / name
        fetch_pinned(zpath, url, digest)
        with zipfile.ZipFile(zpath) as archive:
            for entry in archive.infolist():
                if Path(entry.filename).suffix.lower() in {".mp3", ".ogg", ".wav", ".txt"}:
                    archive.extract(entry, SFX_EXT_DIR / zpath.stem)


HULL_PACKS = {
    "orbital-white.zip": (
        "https://cdn.livepbr.com/recipes/orbital-white-cleanroom-bulkhead-panels/orbital-white-cleanroom-bulkhead-panels_2k_pbr.zip",
        "8249fb42b57e5da9eca7e5a1e4cc46c6a3fee4e06cdd7e9f76fb96fc0f61b874",
    ),
    "louver.zip": (
        "https://cdn.livepbr.com/recipes/scifi-gunmetal-cyan-louver-vent-grille/scifi-gunmetal-cyan-louver-vent-grille_1k_pbr.zip",
        "a0cf6c5a251cde1bb00ad48307c8502a76a5cd102f2a0df2777648c17c4ecd8d",
    ),
    "carbon.zip": (
        "https://cdn.livepbr.com/recipes/scifi-cyber-graphite-cyan-hex-armor/scifi-cyber-graphite-cyan-hex-armor_1k_pbr.zip",
        "00cdb28467d7d164c98f707c018ed7b28666fdd684fde2a043bd89079ab5585c",
    ),
}


def fetch_hulls():
    dest = ROOT / "build" / "textures"
    dest.mkdir(parents=True, exist_ok=True)
    for name, (url, digest) in HULL_PACKS.items():
        package = HULL_DIR / name
        fetch_pinned(package, url, digest)
        family = {"orbital-white.zip": "Panel", "carbon.zip": "Scale", "louver.zip": "Vent"}[name]
        maps = {"BaseColor": "Color", "NormalGL": "Normal", "Roughness": "Roughness"}
        if family != "Panel":
            maps["Emissive"] = "Lights"
        with zipfile.ZipFile(package) as archive:
            for source, channel in maps.items():
                entry, = [f for f in archive.namelist() if f.endswith(f"_{source}.png")]
                (dest / f"T_Hull_{family}_{channel}.png").write_bytes(archive.read(entry))


def main():
    modes = set(sys.argv[1:]) or {"planets", "nebulae", "sfx", "hulls"}
    if "hulls" in modes:
        fetch_hulls()
    if "planets" in modes:
        for name, (url, digest) in PLANETS.items():
            fetch_pinned(PLANET_DIR / name, url, digest)
    if "nebulae" in modes:
        for name, (url, digest) in NEBULAE.items():
            fetch_pinned(NEBULA_DIR / name, url, digest)
    if "sfx" in modes:
        fetch_sfx()
    print("Done fetching media assets.")


if __name__ == "__main__":
    main()
