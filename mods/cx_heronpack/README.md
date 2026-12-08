# cx_heronpack

Source of the weapon pack example: the S1 Heron of [`cx_heron`](../cx_heron/README.md) as a new weapon,
`iw5_cxheron_mp`, that CodXe IW5 adds to Create a Class, Primary, Sniper Rifles. The stock L118A stays as it is. The
player README is [`README.txt`](README.txt) in this folder. Weapon packs are a CodXe IW5 test feature.

## Build it

```
python build.py --oat <OpenAssetTools folder> --dump <unpacked common_mp folder> --zones <zone folder>
                --texconv <texconv.exe> [--from-blend --blender <blender.exe>] [--xma2encode <xma2encode.exe>]
                [--out <folder>]
```

The arguments are those of `cx_heron` (see its README). `build.py` loads `../cx_heron/build.py` and reads the model,
textures, scope picture and sound from `../cx_heron/source`, so the two folders must sit side by side (in the zip:
`source/cx_heron` and `source/cx_heronpack`). `--from-blend` exports the models from `cx_heron.blend` first. The
stat bars, picture, description and Create-a-Class attachments in `weapons.json` are read from the L96A1's row of
`mp/statsTable.csv` in your `code_post_gfx_mp.ff`.

The result is `<out>/console/weapons/cx_heronpack/` (`mod.ff`, `weapons.json`, `README.txt`); copy it to
`_codxe\games\iw5\weapons\cx_heronpack` on the console and add `"weapons_on": ["cx_heronpack"]` to `codxe.json`.
The build reads the `mod.ff` back and writes `<out>/cx_heronpack/verify.txt` and the camo contact sheet
`<out>/camo/camo_sheet.png`; it stops unless every check passes.

## What the pack holds

- Weapon `iw5_cxheron_mp`: the stock `iw5_l96a1_mp` file with the plain and 13 camo model slots on the Heron, tracer
  `cx_heron`, the red muzzle flashes, the player fire alias `weap_cxheron_fire_plr`, the name string `WEAPON_CXHERON`
  ("S1 Heron") and the scope attachments `cxheronscope` and `cxheronscopevz`. Everything else (damage, range,
  timings, animations, the other attachments and their overrides) is the L96A1's, except the silencer's player sound
  (see cx_heron's Limits).
- Attachments `cxheronscope` and `cxheronscopevz`: the stock `l96a1scope` and `l96a1scopevz` with the scope models
  `viewmodel_cx_heron_scope` / `weapon_cx_heron_scope` and the Heron's scope picture. The class script gives a sniper
  rifle `<name>scope` (here `cxheronscope`), and the Variable Zoom entry becomes `<name>scopevz`.
- Attachments `acog`, `thermal`, `silencer03`, `xmags`, `heartbeat`: unchanged copies of the stock files (the Linker
  needs every attachment of the weapon as a file).
- The Heron's models, materials, images, tracer, effects and loaded sound under the same names as in `cx_heron`.

No stock weapon, model, alias or string is replaced: the build checks that none of the new names exists in
`common_mp`.

## weapons.json

```json
{ "weapons": [ { "name": "iw5_cxheron_mp", "category": "weapon_sniper", "display": "WEAPON_CXHERON",
                 "image": "weapon_l96a1", "description": "PERKS_SNIPER_BOLT", "stats": [85, 95, 100, 20, 66],
                 "attachments": ["acog", "silencer03", "thermal", "xmags", "heartbeat", "vzscope"] } ] }
```

The fields are described in the CodXe IW5 reference, `docs/iw5.md`, "Weapon packs".

## Limits

- The Create-a-Class picture and the kill feed icon are the stock L118A's (`weapon_l96a1`, `hud_icon_l96a1`).
- Shots heard from other players use the stock `weap_l96a1_fire_npc`.
- The attachments have not been tried on this weapon.
- Do not load it together with `cx_heron`: both hold the Heron's models, materials, images, tracer and effects under
  the same names.

## Licence

As `cx_heron`: the S1 Heron is original work by XeCLI and may be copied, changed and used in your own mods without
asking. The stock text files the build rewrites (the weapon file, the attachment files, one alias row, two effect
files) remain the game's.
