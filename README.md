<p align="center"><img src="docs/images/header.png" width="888" alt="Starter Pack v1.0.1: example mods for CodXe IW5, with sources to build your own"></p>

<p align="center">
  <a href="https://github.com/xecli/iw5-xbox-starter-pack/releases"><img src="docs/images/badge-release.svg" alt="Release v1.0.1"></a>
  <a href="#install"><img src="docs/images/badge-platform.svg" alt="Platform: Xbox 360, MW3 TU24"></a>
</p>

<p align="center">
  <a href="https://discord.gg/ANHJMytHd7"><img src="docs/images/button-discord.svg" width="250" height="40" alt="Join us on Discord"></a>
  <a href="https://www.patreon.com/c/XeCLI"><img src="docs/images/button-patreon.svg" width="250" height="40" alt="Support us on Patreon"></a>
  <a href="https://x.com/saveeditors"><img src="docs/images/button-x.svg" width="250" height="40" alt="Follow us on X: @saveeditors"></a>
</p>

Optional content for [CodXe IW5](https://github.com/xecli/codxe/tree/iw5), the mod and custom map plugin for Call of
Duty: Modern Warfare 3 on the Xbox 360 (title update 24). CodXe IW5 on its own keeps the game's stock look and brings
only CodJumper. This pack gives it a look, a game mode and a small test map, and gives modders one working example of
each kind of mod, with its source and the tools to build it.

## What you get

On as soon as you install it:

- The CodXe IW5 menu theme: dark green clouds, a teal selection bar and a new menu background.
- Menu fonts (`cxfonts`): redrawn menu and HUD fonts with Xbox button icons.
- Global Thermonuclear War (`gtnw`) as a playable game mode, on Terminal.
- Test Room: one small room for trying mods and bots. Free-for-all, Team Deathmatch and Kill Confirmed.

Off until you turn them on:

- 30 example mods, one for each kind of mod: a script, sounds, animations, menus, effects, a weapon with its own
  model, a weapon pack, icons, a sky, rain and snow, a camo set, a tracer, a vehicle and more. See
  [The examples](#the-examples).

For your PC:

- The source of every example and the modding tools that build them.
- One more example as source only: new armour on the player models (`cx_reskin`). Its built `mod.ff` is not in
  the pack; you build it from your own game files.

## Install

You need [CodXe IW5 v1.0.0](https://github.com/xecli/codxe/tree/iw5) installed and working.

1. Download `starter-pack-v1.0.1.zip` from this repository's
   [Releases](https://github.com/xecli/iw5-xbox-starter-pack/releases) (it is also on the [CodXe IW5 release
   page](https://github.com/xecli/codxe/releases)) and extract it on your PC. It holds `_codxe` (for the console), and
   `source` and `tools` (for your PC).
2. Copy the `_codxe` folder into the game folder, for example `Hdd:\Games\Modern Warfare 3\`, and let it merge with
   the `_codxe` folder that is there.
3. Restart the game.

> [!IMPORTANT]
> The pack brings its own `codxe.json` and replaces yours. If you already load mods, back your file up first and add
> your lines back afterwards.

The menus now have the new look. Global Thermonuclear War is in **Alternate game modes**, and Test Room is in the
**CUSTOM MAPS** row of the Private Match, System Link and Split Screen map lists.

The pack is for Private Match, System Link and Split Screen. Never play public matches with it; read the
[Xbox Live note](https://github.com/xecli/codxe/tree/iw5#xbox-live) before you sign in.

## Try an example

The examples are in `_codxe\games\iw5\mods\` but nothing loads them yet. To turn one on, add its folder name to
`"base_mods"` in `_codxe\games\iw5\codxe.json` and restart the game:

```json
{
  "base_mods": ["cxfonts", "cx_hello"],
  "active_mod": "",
  "menu_theme": "codxe"
}
```

Start a Private Match. At your first spawn a white line in the middle of the screen reads
`Hello <your name>: cx_hello is running`.

`"base_mods"` takes at most four mods, the fonts included. With
[Bot Warfare SE](https://github.com/xecli/iw5-bot-warfare-xenon/tree/xenonse) installed, keep it in the list:
`"base_mods": ["cxfonts", "bot_warfare", "cx_hello"]`. To turn an example off, take it out of the list; the folder
may stay.

## The examples

Each example has a `README.txt` in its folder that says what you see or hear, how to change it and how to build it
again. Its source is in the zip's `source` folder (in this repository: `mods/<example>/`).

**Scripts**

- `cx_hello`: one new script that greets you at your first spawn. The one to start with.
- `cx_fx`: a new smoke effect, played by a script in front of you.
- `cx_popup`: a new menu, opened by a script after your first spawn.
- `cx_waypoints`: Bot Warfare waypoints for the test room.
- `cx_stockscript`: the game's own Team Deathmatch script, replaced by a copy that shows a line at every spawn.

**Game rules and settings**

- `cx_killstreaks`: the killstreak table, with the UAV at 2 kills instead of 3.
- `cx_config`: a loose config file: after you choose System Link, the minimap is half as large again.
- `cx_attachment`: the suppressor attachment: a gun with a Suppressor fires about four times as fast.
- `cx_vehicle`: the Assault Drone's vehicle file: it drives and turns about four times as fast.
- `cx_physpreset`: a physics preset: the metal buckets on Village fly far when shot.

**Text, menus and sound**

- `cx_examples`: five small replacements in one mod: a menu text, a tint for Dome, a green smoke grenade, loading
  screen tips and a cursor chime.
- `cx_hudmenu`: the in-game HUD with an amber weapon panel.
- `cx_menusound`: the menu cursor plays a chime.
- `cx_menumusic`: new music in the main menu.
- `cx_weaponsounds`: your own gunfire, footsteps and landings.

**Effects**

- `cx_tracer`: the assault rifle tracer: thick and magenta, on every shot.
- `cx_surfacefx`: the surface effects table: spark bursts where your empty cases land.
- `cx_rain`: rain on Dome, with splashes at your feet, grey fog, a darker vision file and an overcast sky.
- `cx_snow`: snow on Dome, with thick white fog, a cold vision file and a pale snow sky.

**Pictures**

- `cx_icons`: 27 menu and HUD pictures: emblem, title, prestige icons, scope overlays, hit marker, a plan of Dome.
- `cx_skybox` and `cx_loadscreen`: a new sky and a new loading screen for Dome.
- `cx_gloves`: the gloves as matte tan suede.
- `cx_camos`: a camo set with three new camos, BASALT, TIDEWATER and EMBER. It lives in `camos\`, not `mods\`, and is
  turned on with `"camo_set": "cx_camos"`.

**Weapons, models and animations**

- `cx_heron`: the S1 Heron, a sniper rifle with its own model, in the place of the L118A.
- `cx_heronpack`: the S1 Heron as a weapon pack, an extra sniper rifle in Create a Class next to the L118A. Weapon packs
  are a CodXe IW5 test feature. It lives in `weapons\`, not `mods\`, and is turned on with `"weapons_on":
  ["cx_heronpack"]`.
- `cx_wpnicon`: a new weapon with its own HUD and kill icon.
- `cx_anim_viewmodel`, `cx_anim_sprint`, `cx_anim_newname`: a first-person idle, third-person sprints, and an
  animation under a new name.
- `cx_reskin`: new armour and gloves for both teams. Source only: you build it from your own game files
  ([its README](mods/cx_reskin/README.md)).

`cxfonts` (fonts) and `gtnw` (a game mode) are the two mods the pack turns on. They are not among the examples
above and have no folder in `source`; `gtnw` keeps its script source, `gtnw.gsc`, next to the built script.

When two examples replace the same thing, the one listed later in `"base_mods"` wins: `cx_examples` and
`cx_menusound` both replace the cursor sound, and `cx_anim_sprint` and `cx_anim_newname` both change the SMG sprint.
`cx_rain` and `cx_snow` replace the same vision file and sky of Dome, so load only one of them, and neither with
`cx_skybox` (the same sky) or `cx_examples` (the same vision file).

## Make your own mod

- [Your first mod](docs/first-mod.md): change the text of `cx_hello`, build it on your PC and see it in the game.
  About 15 minutes, and it ends with a mod of your own.
- [The tools](tools/README.md): build all examples, build one script, convert a Plutonium `.iwd`, and the model,
  animation, image, sound and map tools.
- Coming from Plutonium: [what works differently on the
  console](https://github.com/xecli/codxe/blob/iw5/docs/from-plutonium.md).
- Everything a mod can hold, and every limit:
  [the CodXe IW5 reference](https://github.com/xecli/codxe/blob/iw5/docs/iw5.md).
- How fastfiles and assets are built: the
  [OpenAssetTools IW5 Xbox 360 guide](https://xecli.github.io/OpenAssetTools/).

## Remove a part

Each part can go on its own. Restart the game after a change.

- Theme: take `"menu_theme"` out of `codxe.json`.
- Background and promo picture: delete the three files in `_codxe\games\iw5\images\`.
- Fonts: take `cxfonts` out of `"base_mods"` and delete `mods\cxfonts`.
- Global Thermonuclear War, Test Room: delete `mods\gtnw` or `usermaps\mp_testroom`.

## Good to know

- Global Thermonuclear War needs a map with a nuke site. Of the stock maps only Terminal has one, so other stock maps
  are refused in the lobby.
- The fonts add 10 materials to every match. The largest stock maps (Resistance, Decommission, Piazza and Fallen)
  have room for only about 20 from mods, and CodXe IW5 refuses a lobby start that would go over.
- Gold and other shiny camos look flat in the test room. On stock maps they shine as usual.
- New sounds need `xma2encode` from the Xbox 360 SDK, which is not included and is not a public download. The sound
  examples come with their sounds already encoded.

## Get help

- Discord: ask in `#help` on the XeCLI Discord: https://discord.gg/ANHJMytHd7
- GitHub Issues: report a bug on
  [xecli/iw5-xbox-starter-pack](https://github.com/xecli/iw5-xbox-starter-pack/issues).
- First checks: [Troubleshooting](https://github.com/xecli/codxe/blob/iw5/docs/troubleshooting.md).

Attach `codxe.log` and `codxe.prev.log` from `_codxe\games\iw5\`, your `codxe.json`, the map and mode, and what you did.

## For contributors

This repository is the source the zip is built from: `console/_codxe/` is the console tree, `mods/<example>/` the
source of each example, `tools/` the modding tools, and `README.txt` the README that goes in the zip.
[CONTRIBUTING.md](CONTRIBUTING.md) says what may go in and how the zip is made.

## Credits

The examples, the theme, the fonts and the test room are by XeCLI and may be copied, changed and used in your own mods.
Questrial by Joe Prince (SIL Open Font License 1.1); textures and the sky photo from [Poly Haven](https://polyhaven.com)
(CC0). Built with [OpenAssetTools IW5 Xbox 360](https://github.com/xecli/OpenAssetTools/tree/iw5-xenon), our fork of
[OpenAssetTools](https://github.com/Laupetin/OpenAssetTools) by Laupetin and its contributors and
[gsc-tool](https://github.com/xensik/gsc-tool) by xensik. The full list is in [THIRD-PARTY.md](THIRD-PARTY.md).

Call of Duty: Modern Warfare 3 is a game by Infinity Ward and Activision. This project is not affiliated with them.

## Related projects

- [CodXe IW5](https://github.com/xecli/codxe/tree/iw5): the plugin. Install it first.
- [Starter Pack](https://github.com/xecli/iw5-xbox-starter-pack) (this repository): menu theme, fonts, Global
  Thermonuclear War, a test room, 30 example mods and one source-only example, each with its source.
- [Bot Warfare SE 2.4.1-XenonSE](https://github.com/xecli/iw5-bot-warfare-xenon/tree/xenonse): bots, with a host menu
  made for a TV and a controller.
- [IW5 Xbox Script Collection](https://github.com/xecli/IW5-Xbox-Script-Collection/tree/xbox-ports): game modes and
  gameplay scripts, ported from Resxt's Plutonium scripts.
- [OpenAssetTools IW5 Xbox 360](https://github.com/xecli/OpenAssetTools/tree/iw5-xenon): the PC tools that build
  fastfiles and assets. Its guide is at [xecli.github.io/OpenAssetTools](https://xecli.github.io/OpenAssetTools/).
