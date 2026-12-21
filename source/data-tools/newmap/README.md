# The map (docs/tv, docs/tvm, docs/tvc, docs/zephras, docs/isle-baked.webp)

Working scripts that made the site's map from the WoW: Forever client files (build 1.60.1.71427, via wago.tools).
They were run by hand, in roughly this order, with paths pointing at a scratch folder (`/tmp/...`); they are kept
here as the record of how each picture was made, not as a one-step build.

1. Game data: `wdl.py` (continent height files), `adt.py` / `adt2.py` (every map tile's terrain heights, water level
   and liquid type, area ids), `heights.py` (game tile to map units), `terrain.py`.
2. Far map, 3 pixels a map unit (`docs/tv/d_<row>_<col>.webp`, 1024-pixel tiles, lossless): `repaint.py` repaints
   the game minimap (source/old-map/minimap) with hill shading from the heights, coasts, lakes and rivers from the game's water,
   a dark sea with lit shallows; `flat.py` and `quilt.py` fill the minimap's flat filler patches and holes with
   nearby minimap detail; `islands.py` paints the few world-map islands that have no game terrain.
   `maelstrom.py` (style D: shaded funnel, foam along the spiral arms, soft green glow in the eye) and `clouds.py` make the turning Maelstrom (two layers) and the cloud layer. `surround.py` makes `tv/sea.webp`, the open sea past the sheet's edges (wide screens show some of it).
3. Mid and close tiles, one per game map tile (`docs/tvm` 256 px, `docs/tvc` 512 px, lossless): `close2.py` takes
   the game's own minimap tile, tones it to the far map with a smooth color field (`dfield.py`), draws the game's
   shorelines from its water, and keeps piers, bridges and ships over water. Their outlines come from the game's
   object placements and models (`obj0.py`, `wmoroot.py`, `wmogeo.py`, `m2geo.py`, `fp.py`, `fpall.py`,
   `fpmerge.py`); `texrender.py` and `m2tex.py` draw the textured models top-down where the minimap has none.
   `install.py` copies tiles in and patches the far map.
4. Zephras Isle: `islebake2.py` (the island's own minimap, Map 2991, with its lakes from its terrain files) writes
   docs/zephras and docs/isle-baked.webp.
5. Place names: `labels.py` (continents) and `islelabels.py` (Zephras Isle) from AreaTable and the map tiles' area
   ids -> `tvl` in source/src/gdata.js. `watermask.py` -> `water` (where boat icons may sit).
