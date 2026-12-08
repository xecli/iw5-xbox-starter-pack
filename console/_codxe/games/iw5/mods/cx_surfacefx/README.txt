cx_surfacefx: a surface effects example for CodXe IW5
=====================================================

Part of the CodXe IW5 Starter Pack (Call of Duty: Modern Warfare 3, Xbox 360,
title update 24). Off until you turn it on.

What it does
------------
Small spark bursts flash where your empty cases land. Nothing else changes.

When an empty case from a gun comes to rest, the game plays a small effect
on the surface it lands on. Which effect, for which case and which surface,
comes from the game's surface effects table, an asset with an empty name.
The mod carries that table in its mod.ff under the same empty name, so the
game uses it in place of its own. Every effect in it is the game's own spark
burst, misc/spark_death: six kinds of case (20mm, ammo case, pistol, rifle,
belt link, shotgun shell) on 31 kinds of surface.

Turn it on
----------
Add "cx_surfacefx" to "base_mods" in _codxe\games\iw5\codxe.json, for
example:

    {
      "base_mods": ["cxfonts", "cx_surfacefx"],
      "active_mod": "",
      "menu_theme": "codxe"
    }

With Bot Warfare: "base_mods": ["cxfonts", "bot_warfare", "cx_surfacefx"].
"base_mods" takes at most four mod folders. Restart the game after a change
to codxe.json. Turn it off: take "cx_surfacefx" out of codxe.json again.

Do not load it together with another mod that replaces the surface effects
table: the mod listed later in codxe.json wins.

What you see
------------
In a match (Private Match, System Link or Split Screen), stand on a hard
floor (concrete, tiles, metal), look down at your feet and fire a few shots
with a rifle. Small bursts of sparks flash on the floor where the empty
cases come to rest. Without the mod there are no sparks.

Change it and build it again
----------------------------
The source is in the folder source\cx_surfacefx of the Starter Pack zip:

    zone.txt              one line: surfacefx,""  ("" is the empty name)
    assets\surfacefx\.json
                          the game's table, every effect changed
    build.py              links mod.ff and checks it

.json is an OpenAssetTools surface effects file. Its "table" holds six
rows, one per kind of case in the order above; each row names an effect for
each surface (default, bark, brick, carpet, concrete, metal, wood ...). Put
another effect name in a row, then, in source\cx_surfacefx:

    python build.py --oat <folder with Linker.exe> --zones <folder with the two .ff>

You need Python 3, OpenAssetTools IW5 Xbox 360 (the oat-xenon zip from its
Releases page) and two zone files copied from your own console's game folder:
common_mp.ff and code_post_gfx_mp.ff (the Linker loads them, so the spark
effect and its material become references instead of copies). build.py
unpacks the new mod.ff again and stops unless the table reads back as
written and holds the effect named in build.py at three places (change them
there too). The result is build\console\mods\cx_surfacefx\mod.ff: copy it
to _codxe\games\iw5\mods\cx_surfacefx\ on the console and restart the game.

Good to know
------------
- An effect you name must be loaded in every match: common_mp.ff's own
  effects are. A new effect of your own would go into the same mod.ff (not
  tried with this table; cx_fx shows how to make a new effect).
- The impact effects table (what a bullet hit on a wall or the ground
  shows) looks like this one but cannot be changed this way: each map
  brings its own impact table, which takes the place of the mod's when the
  map loads.

Licence
-------
surfacefx/.json is an asset of Call of Duty: Modern Warfare 3 (Infinity
Ward, Activision), unpacked with OpenAssetTools, with every effect name
changed; it is here only so the example can be built and is of no use
without the game. The build script and this text were written for this
Starter Pack by XeCLI and may be copied, changed and used in your own mods
without asking.
