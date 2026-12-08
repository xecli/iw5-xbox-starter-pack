cx_tracer: a tracer example for CodXe IW5
=========================================

Part of the CodXe IW5 Starter Pack (Call of Duty: Modern Warfare 3, Xbox 360,
title update 24). Off until you turn it on.

What it does
------------
Assault rifles draw a thick magenta tracer on every shot. Nothing else
changes: damage, recoil and sound stay as they are.

The mod carries the game's assault rifle tracer, assaultrifle, in its mod.ff
under the stock name, so the game uses it in place of its own. Four things
are changed: the tracer is drawn on every shot (the game draws one every 3
shots), it is four times as wide (32 instead of 8) and as long (400 instead
of 100), and every colour of its colour ramp is opaque magenta instead of
pale white and pink.

Turn it on
----------
Add "cx_tracer" to "base_mods" in _codxe\games\iw5\codxe.json, for example:

    {
      "base_mods": ["cxfonts", "cx_tracer"],
      "active_mod": "",
      "menu_theme": "codxe"
    }

With Bot Warfare: "base_mods": ["cxfonts", "bot_warfare", "cx_tracer"].
"base_mods" takes at most four mod folders. Restart the game after a change
to codxe.json. Turn it off: take "cx_tracer" out of codxe.json again.

Do not load it together with another mod that replaces the assaultrifle
tracer: the mod listed later in codxe.json wins.

What you see
------------
In a match (Private Match, System Link or Split Screen), fire an assault
rifle: M4A1, M16A4, SCAR-L, CM901, Type 95, ACR 6.8, AK-47, FAD or MK14.
Every shot sends a thick magenta streak flying from the gun along the path
of the bullet. Submachine guns, light machine guns, pistols and sniper
rifles keep their own, stock tracers.

Change it and build it again
----------------------------
The source is in the folder source\cx_tracer of the Starter Pack zip:

    zone.txt                 one line: tracer,assaultrifle
    assets\tracer\assaultrifle
                             the game's tracer with the changes above
    build.py                 links mod.ff and checks it

The tracer file is one line of key\value pairs after the word TRACER:
material, drawInterval (one tracer every so many shots), speed, beamLength,
beamWidth, screwRadius and screwDist (the corkscrew), then five colours,
colorR0 to colorA4, from the start of the tracer to its end (red, green,
blue, opacity, each 0 to 1). Change a value, then, in source\cx_tracer:

    python build.py --oat <folder with Linker.exe> --zones <folder with the two .ff>

You need Python 3, OpenAssetTools IW5 Xbox 360 (the oat-xenon zip from its
Releases page) and two zone files copied from your own console's game folder:
common_mp.ff and code_post_gfx_mp.ff (the Linker loads them, so the tracer's
material gfx_tracer becomes a reference instead of a copy). build.py
unpacks the new mod.ff again and stops unless the tracer reads back as
written and holds the values named in build.py (change them there too). The
result is build\console\mods\cx_tracer\mod.ff: copy it to
_codxe\games\iw5\mods\cx_tracer\ on the console and restart the game.

Good to know
------------
- The game has one tracer per group of guns: assaultrifle, smg, lmg, sniper,
  pistol, shotgun, and a few for vehicles. A weapon names its tracer in its
  weapon file (tracerType). To change another group, unlink common_mp.ff
  with the OpenAssetTools Unlinker, take its file from the tracer folder and
  link it the same way.
- Keep the five colours and their opacity in the file even when you change
  only one; the whole tracer is replaced.

Licence
-------
tracer/assaultrifle is an asset of Call of Duty: Modern Warfare 3 (Infinity
Ward, Activision), unpacked with OpenAssetTools, with the values above
changed; it is here only so the example can be built and is of no use
without the game. The build script and this text were written for this
Starter Pack by XeCLI and may be copied, changed and used in your own mods
without asking.
