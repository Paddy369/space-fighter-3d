"""Compose docs/fleet.jpg from one `sheet` render per ship. Needs Pillow.

Render each ship first:
  blender -b --factory-startup --python-exit-code 1 --python blender/terran_hull.py -- --ship dart --look build/sheet/dart --shots sheet
"""

from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fleet.catalog import DESIGNS

FONTS = ROOT / "unreal/SpaceFighter/Content/Fonts"
WIDTH, COLUMNS, GAP, MARGIN, LABEL = 3000, 5, 24, 60, 110
CELL = (WIDTH - 2 * MARGIN - (COLUMNS - 1) * GAP) // COLUMNS
TALL = round(CELL * .625)
COLOURS = {"Terran": (120, 200, 255), "Katuri": (255, 140, 90), "Syrrith": (110, 230, 120), "Ozuun": (180, 130, 255), "Aurean": (240, 190, 80)}


def font(pattern, size):
    return ImageFont.truetype(str(next(FONTS.glob(pattern))), size)


def main():
    fleets = [(name, [(k, d) for k, d in DESIGNS.items() if d.faction == name]) for name in dict.fromkeys(d.faction for d in DESIGNS.values())]
    rows = [-(-len(ships) // COLUMNS) for _, ships in fleets]
    sheet = Image.new("RGB", (WIDTH, 150 + sum(110 + n * (TALL + LABEL) for n in rows)), (1, 3, 9))
    draw = ImageDraw.Draw(sheet)
    title, label, small = font("Chakra*.ttf", 46), font("Chakra*.ttf", 34), font("Barlow*.ttf", 27)
    draw.text((MARGIN, 45), f"SPACE FIGHTER 3D  /  {len(DESIGNS)} VESSELS", font=title, fill=(235, 240, 245))
    y = 150
    for (name, ships), count in zip(fleets, rows):
        draw.text((MARGIN, y), f"{name.upper()}  /  {len(ships)}", font=title, fill=COLOURS.get(name, (200, 200, 210)))
        y += 90
        for i, (key, design) in enumerate(ships):
            x, top = MARGIN + i % COLUMNS * (CELL + GAP), y + i // COLUMNS * (TALL + LABEL)
            with Image.open(ROOT / "build/sheet" / key / "sheet.png") as shot:
                sheet.paste(shot.convert("RGB").resize((CELL, TALL), Image.LANCZOS), (x, top))
            draw.text((x + 8, top + TALL + 6), "Starbase 69" if key == "starbase" else key.title(), font=label, fill=(235, 240, 245))
            draw.text((x + 8, top + TALL + 50), f"{design.role}  ·  {design.length_m} m", font=small, fill=(150, 165, 180))
        y += count * (TALL + LABEL) + 20
    sheet.save(ROOT / "docs/fleet.jpg", quality=86)


if __name__ == "__main__":
    main()
