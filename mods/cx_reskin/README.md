# cx_reskin

Futuristic armour for both teams, on our own copies of the stock Modern Warfare 3 player models:

- **Allies "Gunmetal"** (a copy of the Delta Force body): gunmetal plates, a matte black undersuit, thin cyan trims,
  a black balaclava and dark tactical gloves with cyan accents.
- **Axis "Ember"** (a copy of the Spetsnaz LMG class body): charcoal plates, glowing orange trims, a helmet mask with
  an amber visor band and a respirator, and dark tactical gloves with orange accents.

It is a model swap, as PC model mods do it: own models, materials and pictures under new names inside `mod.ff`, and a
script that sets them on every player (bodies, heads and your own first-person hands). Nothing stock is replaced and
no loose-image slots are used.

## Build and install

Source only: `mod.ff` holds copies of six stock meshes, so you build it from a dump of your own game files.

```
python build.py --oat <OpenAssetTools folder> --gsc-tool <gsc-tool.exe> --dump <mp_dome dump> --zones <zone folder>
```

- `--oat`: OpenAssetTools IW5 Xbox 360 (the folder with `Linker.exe`, `Unlinker.exe` and `XenonImageConverter.exe`).
- `--dump`: `mp_dome.ff` unpacked with that Unlinker (`Unlinker.exe -o <folder> mp_dome.ff`).
- `--zones`: a folder with `code_post_gfx_mp.ff` and `common_mp.ff` from your own console.
- Needs numpy and Pillow 11.2 or later. `python build.py --help` lists every option.

Copy `build/console/mods/cx_reskin` to `_codxe\games\iw5\mods\cx_reskin\` and add `"cx_reskin"` to `"base_mods"` in
`codxe.json`. `paint_reskin.py` draws the pictures in `textures/` again if you change them.

## Things to know

- Team modes only: Free-for-all keeps the stock models.
- A player who becomes a juggernaut keeps the suit until the next spawn or class change.
- The mod adds 13 materials and about 13 MB of zone memory to every map.
- The plates are paint on the stock gear (the stock normal maps are kept), not new geometry.

## Fixes

- The gloves looked like a test grid. Cause: one bright team colour with a grid. Fix: tactical gloves painted from
  the hand joints, with the team colour only as an accent.
- The script set no model on the console. Cause: it used script constructs the console did not run. Fix: the script
  uses only constructs that run on the console.
- Hitches, and some parts stayed stock. Cause: loose images replaced streamed stock images. Fix: a model swap inside
  `mod.ff`, with no loose images.

## Credits

The pictures, the generator, the build and the script are our own work (XeCLI). The meshes come from your own copy of
the game.
