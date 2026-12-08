# Modding tools

PC tools for making CodXe IW5 mods for Call of Duty: Modern Warfare 3 on the Xbox 360 (title update 24). They work
together with [OpenAssetTools IW5 Xbox 360](https://github.com/xecli/OpenAssetTools/tree/iw5-xenon), which builds the
fastfiles; its [guide](https://xecli.github.io/OpenAssetTools/) explains each kind of asset. If you have not built a mod
yet, start with [Your first mod](https://github.com/xecli/iw5-xbox-starter-pack/blob/main/docs/first-mod.md).

## Set up

You need Python 3.10 or later. The script, zone, map and sound tools use only the standard library. The model,
animation and image tools also need numpy and Pillow 11.2 or later:

```
pip install numpy pillow
```

Every tool prints its help with `--help`. To check that a tool runs on your PC, give it `--self-test`, for example:

```
python tools/zone/mkzone.py --self-test
```

The tools with a self-test are `zone/mkzone.py`, `map/clone_map.py`, `sound/make_sound.py`, `images/make_dds.py`,
`weapon/rebind_weapon.py` and `rig/rig_player.py`. Each self-test makes its own small files in a temporary folder
and checks the result. It needs no game files, no Blender and no OpenAssetTools.

## The tools

- `build_script.py`: one `.gsc` to a `.gscbin` the console can load ([below](#build-one-script)).
- `convert_iwd.py`: a Plutonium `.iwd` to a mod folder ([below](#convert-a-plutonium-iwd)).
- `zone/link_mod.py`: links a mod folder (`zone.txt` and `assets/`) into `mod.ff`, with stock assets as references.
  `zone/mkzone.py` writes the zone file from a first link's log.
- `images/make_dds.py`: PNG to DDS with every mip level; shows what a DDS holds; writes camo masks.
- `sound/make_sound.py`: checks a WAV, writes the alias list and the falloff curve, checks an `.xma`.
- `anim/anim_pack.py`: Mixamo FBX or BVH animations to a `mod.ff` that replaces stock player animations (uses
  Blender).
- `weapon/rebind_weapon.py`: a weapon mesh from Blender or another game onto the bones of a stock MW3 weapon.
- `rig/rig_player.py`: a Mixamo-rigged character onto the stock player skeleton.
- `map/clone_map.py`: a new custom map from the dump of an existing one, such as Test Room.

What you bring yourself: the stock files the tools read (zones, models, animations) come from your own console
through OpenAssetTools' Unlinker. Nothing from the game is included. New sounds need `xma2encode` from the Xbox 360
SDK, which is not included and is not a public download; `sound/make_sound.py` does every other step.

## Build one script

```
python tools/build_script.py --gsc-tool <gsc-tool.exe> <path>/maps/mp/gametypes/war.gsc --out <mod folder>
```

The script is compiled with [gsc-tool 1.4.10](https://github.com/xensik/gsc-tool), its vector constants are fixed,
and the `.gscbin` is written at its game path under `--out`. The game path comes from the folders in the file's
path, starting at `maps/` or `scripts/`; give `--as maps/mp/gametypes/war` when the path does not show it.

> [!WARNING]
> A script compiled with gsc-tool alone can freeze the console when it uses a vector constant such as `( 0, 0, 50 )`.
> This tool always runs the fix. For a script you compiled yourself, run `mods/cx_hello/fix_vectors.py`
> (`source\cx_hello\fix_vectors.py` in the zip) on the `.gscbin` before you link it:
> `python fix_vectors.py <gsc-tool.exe> <script>.gscbin`.

## Convert a Plutonium .iwd

```
python tools/convert_iwd.py <file.iwd> [more.iwd ...] --out <mods folder> [--name <mod name>] [--gsc-tool <gsc-tool.exe>]
```

Each `.iwd` becomes a mod folder under `--out` (with `--name`, all go into one folder). `CONVERT_REPORT.txt` in the
mod folder has a line for every file.

- Images (`.iwi`) become `.dds` with a full set of mip levels.
- Vision, `.cfg`, `.csv`, `.arena` and `.txt` files are copied to the same path.
- Scripts are built into `.gscbin` with `--gsc-tool`, or set aside with the command to build each.
- Sounds are set aside: the console reads no loose sounds, so they go into a `mod.ff` (see `cx_examples`).

A converted image replaces a loaded image of the same name only when the console's image has the same size and
format, which can differ from the PC's: `codxe.log` says `replaced` or `refused` for each. Images the console cannot
load as loose files (other games' IWI, very large files, names over 38 characters) are skipped and reported; put
those in a `mod.ff`. The console takes up to 256 loose images per launch across all mods.

## Build the examples

In the repository, `build_all.py` rebuilds the `mod.ff` of every example from its source:

```
python tools/build_all.py --oat <OpenAssetTools folder> --gsc-tool <gsc-tool.exe> --zones <zone folder>
```

- `--oat`: OpenAssetTools IW5 Xbox 360 `xenon-v1.0.0` or later (the folder with `Linker.exe` and `Unlinker.exe`).
- `--gsc-tool`: gsc-tool 1.4.10, for the script examples.
- `--zones`: a folder with `common_mp.ff` and `code_post_gfx_mp.ff` copied from your own console, for the examples
  that link against the game's assets. Without it only `cx_hello`, `cx_examples`, `cx_menusound`,
  `cx_killstreaks` and `cx_stockscript` are built.

Each example's output goes to its `build/` folder. To build one example, run its own `build.py`
(`python build.py --help` lists the options). The loose-file examples have nothing to build. `cx_heron`,
`cx_heronpack` and `cx_reskin` need more (texconv, a dump of your own game files) and are built on their own: see
their READMEs.
