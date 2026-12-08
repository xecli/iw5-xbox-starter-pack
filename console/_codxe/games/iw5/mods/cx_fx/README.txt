cx_fx: a new effect example for CodXe IW5
=========================================

Part of the CodXe IW5 Starter Pack (Call of Duty: Modern Warfare 3, Xbox 360,
title update 24). Off until you turn it on.

What it does
------------
Adds a new effect, cx_fx/column, written field by field in an OpenAssetTools
effect file (no game effect copied), and plays it from a script: a column of
bright yellow-orange smoke puffs, about 24 units wide and 320 units tall
(two storeys), for about 8 seconds. It uses the game's smoke picture sheet
(material gfx_smk_white_atlas), which every match has loaded.

Turn it on
----------
Add "cx_fx" to "base_mods" in _codxe\games\iw5\codxe.json, for example:

    {
      "base_mods": ["cxfonts", "cx_fx"],
      "active_mod": "",
      "menu_theme": "codxe"
    }

"base_mods" takes at most four mod folders; when two mods replace the same
asset, the one listed later wins. Restart the game after a change to
codxe.json. Turn it off: take "cx_fx" out of codxe.json again.

What you should see
-------------------
In a match, 4 seconds after you spawn, the column stands 200 units in front
of where you stood, and again every 10 seconds while you are alive. Smoke
grenades and other effects look as usual.

Change it and build it again
----------------------------
The source is in the folder source\cx_fx of the Starter Pack zip:

    zone.txt                       the effect and the script
    assets\fx\cx_fx\column.json    the effect
    scripts\cx_fx.gsc              loads it (loadfx) and plays it (playfx)
    build.py                       builds the script, links mod.ff, checks it

You need Python 3, OpenAssetTools IW5 Xbox 360 (the oat-xenon zip) and
two zone files copied from your own console's game folder: common_mp.ff and
code_post_gfx_mp.ff (the Linker loads them, so the game's assets the mod uses
become references instead of copies). Then, in source\cx_fx:

    python build.py --oat <folder with Linker.exe> --zones <folder with the two .ff> --gsc-tool <gsc-tool.exe>

build.py links mod.ff with the pack's tools\zone\link_mod.py, lists it
again and stops unless it holds exactly the assets of zone.txt (and the ones
named in build.py). The result is build\console\mods\cx_fx\mod.ff.

The script is built by the pack's tools\build_script.py (gsc-tool 1.4.10, then
the vector fix), so the build also needs --gsc-tool <gsc-tool.exe>
(https://github.com/xensik/gsc-tool).

The zone lists only the effect and the script; the smoke material becomes a
reference, so it is not copied into mod.ff.

Licence
-------
cx_fx was made for this Starter Pack by XeCLI (the effect values and the
script). All of it, the build script and this text may be copied, changed and
used in your own mods without asking.
