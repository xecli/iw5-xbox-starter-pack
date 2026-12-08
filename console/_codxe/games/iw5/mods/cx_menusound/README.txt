cx_menusound: a sound swap example for CodXe IW5
================================================

Part of the CodXe IW5 Starter Pack (Call of Duty: Modern Warfare 3, Xbox 360,
title update 24). Off until you turn it on.

What it does
------------
One sound swap and nothing else: moving the cursor in a menu plays a
two-note chime instead of the stock click. The mod replaces the sound alias
mouse_over and brings its own sound and falloff curve, all in mod.ff.

The same chime is example E3 of cx_examples. Use one of the two, not both:
the mod listed later in codxe.json wins.

Turn it on
----------
Add "cx_menusound" to "base_mods" in _codxe\games\iw5\codxe.json, for example:

    {
      "base_mods": ["cxfonts", "cx_menusound"],
      "active_mod": "",
      "menu_theme": "codxe"
    }

"base_mods" takes at most four mod folders. Restart the game after a change
to codxe.json. Turn it off: take "cx_menusound" out of codxe.json again.

What you hear
-------------
On the main menu, move the cursor up and down: each move plays the chime.
Every menu that uses the cursor sound plays it.

Change it and build it again
----------------------------
The source is in the folder source\cx_menusound of the Starter Pack zip:

    assets\sound\cx_menusound\chime.wav    the sound, 44.1 kHz mono 16-bit
    assets\sound\cx_menusound\chime.xma    the same sound encoded for the Xbox 360
    assets\soundaliases\mouse_over.csv     the alias row: which file and curve it plays
    assets\soundaliases\cx_menusound_curve.vfcurve   the volume falloff curve
    build.py                               links mod.ff with OpenAssetTools and checks it

You need Python 3 and OpenAssetTools IW5 Xbox 360 (the oat-xenon zip). For
your own sound you also need xma2encode from the Xbox 360 SDK; it is not
included and not a public download. Replace chime.wav, then:

    python build.py --oat <folder with Linker.exe> --xma2encode <path of xma2encode.exe>

Without --xma2encode the build uses chime.xma as it is. build.py unpacks the
new mod.ff again and stops unless the alias, the curve and the sound read
back as written. The result is build\console\mods\cx_menusound\mod.ff.

To swap a different sound, change the first field of the row in
mouse_over.csv (and the file name) to the alias you want to replace, and the
"sound,mouse_over" line in build.py to match.

Licence
-------
cx_menusound was made for this Starter Pack by XeCLI. The chime is the
synthesised sound of cx_examples. All of it, the build script and this text
may be copied, changed and used in your own mods without asking.
