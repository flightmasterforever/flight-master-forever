"""Builds docs/icons/dungeon-raid.png: the game's dungeon icon (top left) and raid icon (bottom right) split
diagonally into one icon, for an entrance that leads to both a dungeon and a raid (Blackrock Mountain).
Run from the repo root: python source/data-tools/dungeon-raid-icon.py"""
from PIL import Image, ImageDraw
d = Image.open("docs/icons/dungeon.png").convert("RGBA")
r = Image.open("docs/icons/raid.png").convert("RGBA")
w, h = d.size
m = Image.new("L", (w, h), 0)
ImageDraw.Draw(m).polygon([(0, 0), (w, 0), (0, h)], fill=255)
out = r.copy()
out.paste(d, (0, 0), m)
out.save("docs/icons/dungeon-raid.png", optimize=True)
