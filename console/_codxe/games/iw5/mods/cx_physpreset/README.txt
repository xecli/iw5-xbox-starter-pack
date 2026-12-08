cx_physpreset: a physics preset example for CodXe IW5
=====================================================

Part of the CodXe IW5 Starter Pack (Call of Duty: Modern Warfare 3, Xbox 360,
title update 24). Off until you turn it on.

What it does
------------
The metal buckets on Village fly far and bounce when you shoot them.
Nothing else changes.

The mod carries the game's physics preset bucket_metal in its mod.ff under
the stock name, so the game uses it in place of its own. A physics preset
says how a loose object that the game moves with physics behaves: how heavy
it is, how much it bounces and slides, and how hard bullets and explosions
push it. Five values are changed:

    mass                 6    to 1    (much lighter)
    bounce               0.1  to 0.9  (bouncy)
    friction             0.5  to 0.1  (slides)
    bulletForceScale     0.6  to 30   (bullets push it 50 times as hard)
    explosiveForceScale  0.18 to 10

Turn it on
----------
Add "cx_physpreset" to "base_mods" in _codxe\games\iw5\codxe.json, for
example:

    {
      "base_mods": ["cxfonts", "cx_physpreset"],
      "active_mod": "",
      "menu_theme": "codxe"
    }

With Bot Warfare: "base_mods": ["cxfonts", "bot_warfare", "cx_physpreset"].
"base_mods" takes at most four mod folders. Restart the game after a change
to codxe.json. Turn it off: take "cx_physpreset" out of codxe.json again.

Do not load it together with another mod that replaces the bucket_metal
preset: the mod listed later in codxe.json wins.

What you see
------------
Start a match on Village (Private Match, System Link or Split Screen). Find
one of the metal buckets standing around the huts and shoot it. The bucket
flies far through the air and bounces when it lands. Without the mod it only
tips over or slides a little.

Change it and build it again
----------------------------
The source is in the folder source\cx_physpreset of the Starter Pack zip:

    zone.txt                     one line: physpreset,bucket_metal
    assets\physic\bucket_metal   the game's preset, five values changed
    build.py                     links mod.ff and checks it

The preset file is one line of key\value pairs after the word PHYSIC: the
five values above, the sound prefix for its impacts (physics_metal) and how
its impact sounds change with speed. Change a value, then, in
source\cx_physpreset:

    python build.py --oat <folder with Linker.exe> --zones <folder with the two .ff>

You need Python 3, OpenAssetTools IW5 Xbox 360 (the oat-xenon zip from its
Releases page) and two zone files copied from your own console's game folder:
common_mp.ff and code_post_gfx_mp.ff (this preset names no other asset, but
build.py loads them as the other examples do). build.py unpacks the new
mod.ff again and stops unless the preset reads back as written and holds
the values named in build.py (change them there too). The result is
build\console\mods\cx_physpreset\mod.ff: copy it to
_codxe\games\iw5\mods\cx_physpreset\ on the console and restart the game.

Good to know
------------
- This preset file was tested on the console on Village, inside a combined
  test mod with other changes.
- A preset changes every object that uses it on every map. common_mp.ff has
  22 presets (propane_tank, cinderblock, bottle_plastic, can_metal,
  car_door ...); which objects a map places with which preset is up to the
  map.

Licence
-------
physic/bucket_metal is an asset of Call of Duty: Modern Warfare 3 (Infinity
Ward, Activision), unpacked with OpenAssetTools, with five values changed;
it is here only so the example can be built and is of no use without the
game. The build script and this text were written for this Starter Pack by
XeCLI and may be copied, changed and used in your own mods without asking.
