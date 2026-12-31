"""Download real CC0 / CC BY 4.0 / Public Domain space imagery and SFX packs,
then extract SFX archives into build/downloads/sfx_extracted/ for curation."""

from hashlib import sha256
from pathlib import Path
import json
import sys
import urllib.parse
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DL_DIR = ROOT / "build" / "downloads"
PLANET_DIR = DL_DIR / "planets"
NEBULA_DIR = DL_DIR / "nebulae"
SFX_ZIP_DIR = DL_DIR / "sfx_zips"
SFX_EXT_DIR = DL_DIR / "sfx_extracted"

UA = {"User-Agent": "SpaceFighter3DAssetTool/1.0 (https://github.com/Paddy369/space-fighter-3d)"}

# Wikimedia Commons filenames (CC BY 4.0 Solar System Scope maps) with fallbacks.
WIKI_FILES = {
    "earth_daymap.jpg": ["File:Solarsystemscope_texture_8k_earth_daymap.jpg", "File:Solarsystemscope_texture_2k_earth_daymap.jpg"],
    "earth_clouds.jpg": ["File:Solarsystemscope_texture_8k_earth_clouds.jpg", "File:Solarsystemscope_texture_2k_earth_clouds.jpg"],
    "earth_nightmap.jpg": ["File:Solarsystemscope_texture_2k_earth_nightmap.jpg"],
    "mars.jpg": ["File:Solarsystemscope_texture_8k_mars.jpg", "File:Solarsystemscope_texture_2k_mars.jpg"],
    "saturn.jpg": ["File:Solarsystemscope_texture_8k_saturn.jpg", "File:Solarsystemscope_texture_2k_saturn.jpg"],
    "saturn_ring_alpha.png": ["File:Solarsystemscope_texture_8k_saturn_ring_alpha.png", "File:Solarsystemscope_texture_2k_saturn_ring_alpha.png"],
    "moon.jpg": ["File:Solarsystemscope_texture_8k_moon.jpg", "File:Solarsystemscope_texture_2k_moon.jpg"],
    "jupiter.jpg": ["File:Solarsystemscope_texture_2k_jupiter.jpg"],
    "venus_atmosphere.jpg": ["File:Solarsystemscope_texture_2k_venus_atmosphere.jpg"],
    "stars_milky_way.jpg": ["File:Solarsystemscope_texture_8k_stars_milky_way.jpg"],
}

# NASA Public Domain JWST/Hubble nebula IDs from images-api.nasa.gov
NASA_NEBULA_IDS = {
    "carina_webb.jpg": "carina_nebula",
    "mystic_mountain_hubble.jpg": "GSFC_20171208_Archive_e002058",
    "rosette_nebula.jpg": "PIA09266",
    "eagle_wise.jpg": "PIA25433",
    "orion_nebula.jpg": "PIA04227",
    "tarantula_search": None,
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


def download_file(url: str, dest: Path, min_bytes: int = 4096) -> bool:
    if dest.is_file() and dest.stat().st_size >= min_bytes:
        print(f"  [skip] {dest.name} ({dest.stat().st_size // 1024} KB)")
        return True
    print(f"  [get ] {dest.name} <- {url}")
    data = http_get_bytes(url, timeout=90)
    if len(data) < min_bytes:
        raise RuntimeError(f"Downloaded file too small ({len(data)} bytes): {url}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)
    print(f"  [ok  ] {dest.name} ({len(data) // 1024} KB)")
    return True


def fetch_wikimedia_planets():
    print("=== Downloading Solar System Scope textures via Wikimedia Commons (CC BY 4.0) ===")
    PLANET_DIR.mkdir(parents=True, exist_ok=True)
    all_titles = []
    for candidates in WIKI_FILES.values():
        all_titles.extend(candidates)
    api = (
        "https://commons.wikimedia.org/w/api.php?action=query&prop=imageinfo"
        "&iiprop=url|size&format=json&titles=" + urllib.parse.quote("|".join(all_titles))
    )
    info = json.loads(http_get_bytes(api).decode("utf-8"))
    url_map = {}
    for page in info["query"]["pages"].values():
        ii = page.get("imageinfo", [{}])[0]
        if ii.get("url"):
            norm = page["title"].replace(" ", "_")
            url_map[norm] = ii["url"]

    for out_name, candidates in WIKI_FILES.items():
        dest = PLANET_DIR / out_name
        if dest.is_file() and dest.stat().st_size >= 4096:
            print(f"  [skip] {out_name} ({dest.stat().st_size // 1024} KB)")
            continue
        ok = False
        for title in candidates:
            u = url_map.get(title.replace(" ", "_"))
            if not u:
                continue
            try:
                download_file(u, dest, min_bytes=4096)
                ok = True
                break
            except Exception as exc:
                print(f"  [warn] failed {title}: {exc}")
        if not ok:
            raise RuntimeError(f"Could not download any candidate for {out_name}")


def fetch_nasa_nebula_by_id(nasa_id: str, dest: Path):
    if dest.is_file() and dest.stat().st_size >= 20000:
        print(f"  [skip] {dest.name} ({dest.stat().st_size // 1024} KB)")
        return
    api = f"https://images-api.nasa.gov/asset/{urllib.parse.quote(nasa_id)}"
    data = json.loads(http_get_bytes(api).decode("utf-8"))
    hrefs = [it["href"] for it in data.get("collection", {}).get("items", []) if it.get("href")]
    # Prefer ~large.jpg (fast, crisp 2K), then ~medium.jpg, then ~orig.jpg
    chosen = None
    for suffix in ("~large.jpg", "~medium.jpg", "~orig.jpg", ".jpg"):
        matches = [h for h in hrefs if h.lower().endswith(suffix)]
        if matches:
            chosen = matches[0].replace("http://", "https://")
            break
    if not chosen:
        raise RuntimeError(f"No JPG asset found for NASA ID {nasa_id}")
    download_file(chosen, dest, min_bytes=20000)


def fetch_nasa_search_nebula(query: str, dest: Path):
    if dest.is_file() and dest.stat().st_size >= 20000:
        print(f"  [skip] {dest.name} ({dest.stat().st_size // 1024} KB)")
        return
    api = "https://images-api.nasa.gov/search?media_type=image&q=" + urllib.parse.quote(query)
    data = json.loads(http_get_bytes(api).decode("utf-8"))
    for item in data.get("collection", {}).get("items", [])[:6]:
        nid = item["data"][0]["nasa_id"]
        try:
            fetch_nasa_nebula_by_id(nid, dest)
            return
        except Exception as exc:
            print(f"  [warn] {nid}: {exc}")
    raise RuntimeError(f"Failed NASA nebula search for {query}")


def fetch_nasa_nebulae():
    print("=== Downloading NASA JWST/Hubble Nebulae (Public Domain) ===")
    NEBULA_DIR.mkdir(parents=True, exist_ok=True)
    for out_name, nid in NASA_NEBULA_IDS.items():
        if out_name == "tarantula_search":
            continue
        try:
            fetch_nasa_nebula_by_id(nid, NEBULA_DIR / out_name)
        except Exception as exc:
            print(f"  [warn] {out_name}: {exc}")
    # Also grab one rich blue/teal nebula (Helix / Southern Ring / Veil) and one green/amber nebula (Lagoon)
    for fname, q in [
        ("helix_nebula.jpg", "helix nebula infrared"),
        ("lagoon_nebula.jpg", "lagoon nebula hubble"),
        ("crab_nebula.jpg", "crab nebula hubble"),
    ]:
        try:
            fetch_nasa_search_nebula(q, NEBULA_DIR / fname)
        except Exception as exc:
            print(f"  [warn] {fname}: {exc}")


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


def main():
    modes = set(sys.argv[1:]) or {"planets", "nebulae", "sfx"}
    if "planets" in modes:
        fetch_wikimedia_planets()
    if "nebulae" in modes:
        fetch_nasa_nebulae()
    if "sfx" in modes:
        fetch_sfx()
    print("Done fetching media assets.")


if __name__ == "__main__":
    main()
