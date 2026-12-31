"""Download real CC0 / CC BY 4.0 / Public Domain space imagery and SFX packs,
then extract SFX archives into build/downloads/sfx_extracted/ for curation."""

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

# Direct OpenGameArt CC0 archive downloads
OGA_ZIPS = {
    "SpaceSFX1.zip": "https://opengameart.org/sites/default/files/SpaceSFX1.zip",
    "sci-fi-sfx.zip": "https://opengameart.org/sites/default/files/sci-fi-sfx.zip",
    "60-sci-fi-sfx_0.zip": "https://opengameart.org/sites/default/files/60-sci-fi-sfx_0.zip",
    "Digital_SFX_Set.zip": "https://opengameart.org/sites/default/files/Digital_SFX_Set.zip",
    "space_shield_sounds.zip": "https://opengameart.org/sites/default/files/space%20shield%20sounds.zip",
    "25-CC0-bang-sfx.zip": "https://opengameart.org/sites/default/files/25-CC0-bang-sfx.zip",
    "100-CC0-SFX_0.zip": "https://opengameart.org/sites/default/files/100-CC0-SFX_0.zip",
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


def fetch_oga_sfx():
    print("=== Downloading OpenGameArt CC0 SFX Archives ===")
    SFX_ZIP_DIR.mkdir(parents=True, exist_ok=True)
    SFX_EXT_DIR.mkdir(parents=True, exist_ok=True)
    for name, url in OGA_ZIPS.items():
        zpath = SFX_ZIP_DIR / name
        try:
            download_file(url, zpath, min_bytes=5000)
        except Exception as exc:
            print(f"  [warn] failed {name}: {exc}")
            continue
        out_dir = SFX_EXT_DIR / zpath.stem
        if not out_dir.exists():
            out_dir.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(zpath, "r") as zf:
                zf.extractall(out_dir)
            print(f"  [ext ] {name} -> {out_dir}")
        else:
            print(f"  [skip] already extracted {zpath.stem}")


def main():
    modes = set(sys.argv[1:]) or {"planets", "nebulae", "sfx"}
    if "planets" in modes:
        fetch_wikimedia_planets()
    if "nebulae" in modes:
        fetch_nasa_nebulae()
    if "sfx" in modes:
        fetch_oga_sfx()
    print("Done fetching media assets.")


if __name__ == "__main__":
    main()
