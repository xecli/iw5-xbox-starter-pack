# cx_heron

Source of the S1 Heron: an original sniper rifle that takes the place of the stock L118A (`iw5_l96a1_mp`; the game
files call the rifle L96A1, the menus L118A) in multiplayer. The player README is [`README.txt`](README.txt) in this
folder.

It is the Starter Pack's example of a whole weapon swap: model, material, camos, lights, scope, tracer, muzzle flash,
fire sound, name and scope picture, with the stock weapon's stats and animations kept.

## Build it

```
python build.py --oat <OpenAssetTools folder> --dump <unpacked common_mp folder> --zones <zone folder>
                --texconv <texconv.exe> [--from-blend --blender <blender.exe>] [--xma2encode <xma2encode.exe>]
                [--out <folder>]
```

- `--oat`: the OpenAssetTools IW5 Xbox 360 folder, with `Linker.exe`, `Unlinker.exe` and `XenonImageConverter.exe`.
- `--dump`: the stock zone `common_mp` unpacked with that Unlinker (`Unlinker.exe -o <folder> common_mp.ff`).
- `--zones`: a folder with `code_post_gfx_mp.ff` and `common_mp.ff` from your own console.
- `--texconv`: DirectXTex `texconv.exe` (https://github.com/microsoft/DirectXTex); optional when it is on the PATH.
- `--from-blend`: export the models from `source/model/cx_heron.blend` first. Without it the committed `.glb` files
  are used and Blender is not needed. `--generate` makes the models again from `source/blender_make_heron.py`
  (`--repaint` also repaints the textures, `--save-model` writes the result to `source/model/`).
- `--blender`: Blender 4.5, for `--from-blend` and `--generate`; optional when it is on the PATH.
- `--xma2encode`: only after you change `source/sounds/rail.wav` (Xbox 360 SDK, not a public download).
- `--out`: where the build goes; default `build/` next to `build.py`.

You also need Python 3.10 or later with numpy and Pillow (`pip install numpy pillow`). `build.py` uses the pack's
`tools/zone/link_mod.py` and `tools/sound/make_sound.py`, two folders up, in the repository and in the zip.

The build stops with a message that names a missing tool or file, and checks the linked `mod.ff` by reading it back
(`<out>/cx_heron/verify.txt`). It also writes a camo contact sheet, `<out>/camo/camo_sheet.png`: every camo on the
Heron next to the stock rifle with the same camo. Copy `<out>/console/mods/cx_heron` to `_codxe\games\iw5\mods\cx_heron`
on the console and add `"cx_heron"` to `"base_mods"`.

## Edit the model

`source/model/cx_heron.blend` holds six collections, one per model. Each has one armature (the stock skeleton,
`<model>_skeleton`) and one mesh (`<model>`):

- `viewmodel_cx_heron`: the rifle in your hands, without the scope. Bones: `j_gun` (root), `j_bolt`, `j_reload`,
  `j_reload_pullback`, `j_ring` and the `tag_*` bones (`tag_acog_2`, `tag_brass`, `tag_clip`, `tag_flash`,
  `tag_heartbeat`, `tag_laser_box`, `tag_scope`, `tag_silencer`, `tag_thermal_scope`).
- `weapon_cx_heron`: the rifle other players see, without the scope: `tag_weapon` (root) and the same `tag_*` bones.
- `viewmodel_l96a1_scope_iw5`, `weapon_l96a1_scope_iw5`: the scope, view and world, on `tag_scope` only.
- `viewmodel_cx_heron_whole`, `weapon_cx_heron_whole`: body and scope in one hidden model, for the build's check and
  the camo sheet; edit them too if you change the shape.

Rules:

1. **Materials.** Use only the two materials in the file: `mq/mtl_cx_heron` (the painted rifle) and
   `mq/mtl_cx_heron_glow` (the unlit lights, a 64x64 palette). The build writes the game materials by these names.
2. **Bones.** Weight every vertex to one existing bone at full weight: `j_gun` for the body, `j_reload` for the bolt
   handle, `j_reload_pullback` for the bolt shroud, `tag_clip` for the magazine (world model: `tag_weapon` and
   `tag_clip`). Do not rename, move or delete bones: the build stops if the skeleton differs from the stock one.
3. **Scale and orientation.** Units are inches; +X forward along the bore, +Z up, the muzzle on `tag_flash`. Moving
   the whole mesh moves it in your hands.
4. **UVs and textures.** One UV map, inside 0..1, on the 1024x1024 atlas of `textures/cx_heron_col.png`. The colour
   map's alpha is the camo mask: paint it where camos should go.
5. **Faces.** Closed solids with outward normals; the build checks this.

Then run `build.py --from-blend`. To keep your change for builds without Blender, export it:
`blender -b source/model/cx_heron.blend --python source/blender_export_heron.py -- source/model <collections>`.

## What the mod replaces

Everything is replaced by name from `mod.ff`; a base mod's asset with a stock asset's name takes its place.

- Weapon `iw5_l96a1_mp`: the 28 model slots (plain and 13 camos, view and world) name the Heron, with its own tracer
  and muzzle flashes and one silencer sound (see Limits). Damage, range, timings, animations and attachments are stock.
- Models `viewmodel_l96a1_scope_iw5` and `weapon_l96a1_scope_iw5` become the Heron's scope, so the ACOG and thermal
  scope still replace it as on the stock rifle.
- Sound alias `weap_l96a1_fire_plr`: your own shot plays `cx_heron/rail`.
- Localize `WEAPON_L96A1`: "S1 Heron" (only this weapon uses the string).
- Attachments `l96a1scope` and `l96a1scopevz` show the Heron's scope picture. `acog`, `thermal`, `silencer03`,
  `xmags` and `heartbeat` are unchanged copies, in the zone only because the Linker needs them (see How it was made).

Everything else is new under a `cx_heron` name (models, materials, images, tracer, effects, sound), or a reference to
a stock asset with no data in `mod.ff`. A camo set that replaces the stock camo images changes the Heron's camos too.

## Camos

MW3 has one model per camo in the weapon file (`gunModel2`..`gunModel14`, `worldModel2`..`worldModel14`; slot n is camo
row n - 1). Each camo model is the plain mesh with a material whose detail map is the camo pattern; the shader adds
`(detail - 0.5) * colour.alpha` to the colour, so the colour map's alpha is the camo mask. Gold uses the gun's
occlusion map, a gold specular map and a strong Fresnel instead.

The Heron does the same: 13 camo models per body (the mesh is stored once), each material the stock L96A1 camo
material with the Heron's images. `source/camo_preview.py` renders every camo on the Heron and the stock rifle and
stops the build when a camo would be too dark or too faint.

## Files

```
build.py                          everything below, in order, with the checks
source/model/cx_heron.blend       the editable model (six collections, see Edit the model)
source/model/*_lod0.glb           each part exported from it; the default build input
source/model/textures/            colour (alpha = camo mask), normal, specular, gold occlusion, light palette, scope picture
source/blender_make_heron.py      how the model was made: boxes and cylinders on the stock skeleton (--generate)
source/paint_heron.py             paints the textures (--repaint)
source/blender_export_heron.py    exports the collections of cx_heron.blend to .glb (--from-blend)
source/blender_assemble_heron.py  puts generated models into cx_heron.blend (--save-model)
source/camo_preview.py            the camo check and contact sheet
source/check_model.py             surface checks (normals outward, winding, tangents)
source/compare_skel.py            compares a model's skeleton with the stock model's
source/sounds/rail.wav, rail.xma  the shot (44.1 kHz mono 16-bit) and its encoded form
```

## How it was made

1. **Model.** `blender_make_heron.py` takes only the skeleton from the stock model and builds the rifle from
   primitives, each part weighted to one stock bone so the stock bolt and magazine animations move it. Body and scope
   are two models, as on the stock rifle.
2. **Lights.** The bulbs and strips use a copy of the stock unlit weapon material, with UVs inside one cell of a
   64x64 palette, so they look the same in shadow and in sun.
3. **Tracer, flash, sound.** A new red tracer; the stock rifle flashes recoloured red under new names; a synthesised
   shot linked as a loaded sound.
4. **Attachments.** The Linker counts an attachment it cannot read as a scope and stops at more than six, so all seven
   attachment files of the weapon are in the zone.
5. **Scope picture.** The stock scope material is shared by five sniper rifles, so the build copies it under a new name
   and points only this rifle's two scope attachments at it. The lens has to be nearly white, the surround black.

## Change it

- Another shape: edit `source/model/cx_heron.blend` (see Edit the model) and build with `--from-blend`; or edit
  `blender_make_heron.py` (parts are plain function calls with sizes in inches) and build with `--generate`.
- Another finish: edit the PNGs in `source/model/textures/` (keep the alpha as the camo mask), or the colours at the
  top of `paint_heron.py` and build with `--generate --repaint`. Check `<out>/camo/camo_sheet.png`.
- Another light colour: repaint a cell of `cx_heron_glow_col.png`.
- Another stock weapon: change `WEAPON`, the donor model names in `MODELS`, the alias and the scope names at the
  top of `build.py`. Check first which model slots, attachments and localize string that weapon has, and whether
  the string or the scope models are shared with other weapons.
- Another shot: replace `source/sounds/rail.wav` (44.1 kHz mono 16-bit) and build with `--xma2encode`.

## Limits

- The gold camo's look comes mostly from the stock gold specular map.
- The menu and kill feed picture (`hud_icon_l96a1`) is the stock one.
- ACOG and thermal scope replace the Heron's scope, as on the stock rifle; their sight pictures are stock.
- The stock weapon file names a silenced shot alias that no multiplayer zone holds; the build uses
  `weap_snipersilenced_fire_npc` instead.
- Shots heard from other players use the stock `weap_l96a1_fire_npc`.

## Licence

The S1 Heron was made for this Starter Pack by XeCLI and is original work: the model is built by script from
primitives, the textures and the scope picture are painted by script, the sound is synthesised. It copies no other
game's weapon. Model, textures, sound, scripts and this text may be copied, changed and used in your own mods without
asking. The small stock text files the build rewrites (the weapon file, the attachment files, one alias row, the two
effect files) remain the game's.
