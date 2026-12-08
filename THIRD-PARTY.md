# Third-party material

- **Questrial font** by Joe Prince, Admix Designs (SIL Open Font License 1.1): some menu fonts in
  `console/_codxe/games/iw5/mods/cxfonts/mod.ff`.
- **Textures** Concrete Tile Facade and Raw Plank Wall, Poly Haven (polyhaven.com), CC0:
  Test Room (`console/_codxe/games/iw5/usermaps/`).
- **Sky photo** "Kloofendal 48d Partly Cloudy (Pure Sky)" by Greg Zaal and Jarod Guest (sky edits), Poly Haven, CC0:
  `console/_codxe/games/iw5/mods/cx_skybox/images/sky_sp_af_chase_ft.dds`.
- **gsc-tool 1.4.10** by xensik (https://github.com/xensik/gsc-tool) and **OpenAssetTools** by Laupetin and
  contributors: used by the build scripts, not included; see their repositories for the licences.

## Game files with a change

These files come from Call of Duty: Modern Warfare 3 (Infinity Ward, Activision). They are here only because an
example changes them and its build needs them; they are of no use without the game. Each example's `README.txt`
says what was changed.

- `gtnw`: the game's Global Thermonuclear War script, decompiled with gsc-tool and set up as a CodXe IW5 mode
  (`console/_codxe/games/iw5/mods/gtnw/maps/mp/gametypes/gtnw.gsc`, `gtnw.gscbin`).
- `cx_hudmenu`: the game's in-game HUD menus, recoloured (`mods/cx_hudmenu/assets/ui_mp/`).
- `cx_weaponsounds`: the game's weapon sound alias files, with the rows of one weapon changed
  (`mods/cx_weaponsounds/assets/soundaliases/`).
- `cx_examples`, `cx_menumusic`, `cx_menusound`: alias files with the example's own rows (`assets/soundaliases/`).
- `cx_popup`: menu files the new menu is built from (`mods/cx_popup/assets/ui_mp/scriptmenus/`).
- `cx_anim_sprint`, `cx_anim_viewmodel`, `cx_anim_newname`: the game's animations with a change, and the animation
  tree and player animation script that name the new one (`assets/xanim/`, `assets/`).
- `cx_wpnicon`: a copy of a stock weapon file under a new name, with a new icon (`mods/cx_wpnicon/assets/weapons/`).
- `cx_killstreaks`: the game's killstreak table with the UAV row's cost changed
  (`mods/cx_killstreaks/assets/mp/killstreaktable.csv`, in `console/_codxe/games/iw5/mods/cx_killstreaks/mod.ff`).
- `cx_stockscript`: the game's Team Deathmatch script, decompiled with gsc-tool, with one line and two functions
  added (`mods/cx_stockscript/scripts/maps/mp/gametypes/war.gsc`, compiled in
  `console/_codxe/games/iw5/mods/cx_stockscript/mod.ff`).
- `cx_attachment`, `cx_tracer`, `cx_vehicle`, `cx_physpreset`, `cx_surfacefx`: one game asset each, unpacked with
  OpenAssetTools, with the values the example's `README.txt` names changed: the suppressor attachment
  (`mods/cx_attachment/assets/attachment/silencer.json`), the assault rifle tracer
  (`mods/cx_tracer/assets/tracer/assaultrifle`), the Assault Drone's vehicle file
  (`mods/cx_vehicle/assets/vehicles/remote_ugv_mp`), the metal bucket's physics preset
  (`mods/cx_physpreset/assets/physic/bucket_metal`) and the surface effects table
  (`mods/cx_surfacefx/assets/surfacefx/.json`), each in the example's `mod.ff`.
- `cx_rain`, `cx_snow`: Dome's edge haze effect, unpacked with OpenAssetTools, with its colours changed
  (`assets/fx/weather/sand_storm_mp_dome_exterior.json`), and the game's material cloud_snowflake01 under a new name,
  with its technique set and sort key changed (`mods/cx_rain/assets/materials/cx_rain_drop_outdoor.json`,
  `mods/cx_snow/assets/materials/cx_snow_flake_outdoor.json`), each in the example's `mod.ff`.
- `cx_config`: the game's System Link config file with one line changed (`default_systemlink.cfg` in
  `mods/cx_config/loose/` and `console/_codxe/games/iw5/mods/cx_config/`).
