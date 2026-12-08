cx_config: a config file example for CodXe IW5
==============================================

Part of the CodXe IW5 Starter Pack (Call of Duty: Modern Warfare 3, Xbox 360,
title update 24). Off until you turn it on.

What it does
------------
After you choose System Link, the minimap in the top-left corner of the
screen is half as large again.

The game runs the config file default_systemlink.cfg each time you choose
System Link in the main Multiplayer menu and each time you pick a game mode
there. This mod carries that file, loose in its folder, with one line
added after the game's line "reset cg_fovscale":

    set compassSize 1.5

compassSize scales the minimap: 1 is the game's own size, 1.5 is half as
large again, 2 is twice the size. Every other line is the game's.

Turn it on
----------
Add "cx_config" to "base_mods" in _codxe\games\iw5\codxe.json, for example:

    {
      "base_mods": ["cxfonts", "cx_config"],
      "active_mod": "",
      "menu_theme": "codxe"
    }

With Bot Warfare: "base_mods": ["cxfonts", "bot_warfare", "cx_config"].
"base_mods" takes at most four mod folders. Restart the game after a change
to codxe.json. Turn it off: take "cx_config" out of codxe.json again.

What you see
------------
Choose System Link in the main Multiplayer menu, host a game and start a
match on any map. From your first spawn the minimap in the top-left corner
is clearly larger than usual. It stays larger in the next matches too: no
file or script of the game sets compassSize back, so it holds until you
restart the game, in every mode. It only changes how the minimap is drawn
on your own screen.

Change it and build it again
----------------------------
There is nothing to build. The source, in the folder source\cx_config of the
Starter Pack zip, is the file itself:

    loose\default_systemlink.cfg   goes into the mod folder next to README.txt

Edit it with any text editor, copy it to _codxe\games\iw5\mods\cx_config\ on
the console and restart the game.

Good to know:
- A config file or other rawfile whose name has no folder in it
  (default_systemlink.cfg, not vision/mp_dome.vision) is not replaced from
  mod.ff: the game keeps its own copy. It works only as a loose file in the
  mod folder, as here.
- CodXe IW5 writes loose files over the game's a little after the menu comes
  up. A file the game runs before that keeps the game's contents for that
  run: default_mp.cfg and the viewsensitivity_*.cfg files are run at start-up
  or when your profile loads, so a loose copy of them comes too late. A file
  run later, as default_systemlink.cfg is, sees the mod's copy.
- The file replaces the whole stock file: keep every line you do not mean
  to change.
- Pick a setting the game does not set back itself. The game's own spawn
  script sets some view settings again for every player as they join a
  match, for example the field of view (cg_fov and cg_fovscale) and the
  crosshair (cg_drawCrosshair), so a config file value for those never shows
  in a match.
- Not every line of this file shows in a match. When a System Link or
  Private Match starts, the match script sets the game rules again from the
  lobby's game settings: time and score limits, lives, health, killcam,
  radar, killstreaks, perks, hardcore, friendly fire, headshots only, and
  third person (scr_thirdPerson and camera_thirdperson). A value for those
  in a config file is overwritten at match start. compassSize is not among
  them.
- codxe.log (in _codxe\games\iw5\) has a line
  "rawfile default_systemlink.cfg replaced at registration: 7716 bytes".

Licence
-------
default_systemlink.cfg is a file of Call of Duty: Modern Warfare 3 (Infinity
Ward, Activision) with one line added; it is here only as the example
and is of no use without the game. This text was written for this Starter
Pack by XeCLI and may be copied, changed and used in your own mods without
asking.
