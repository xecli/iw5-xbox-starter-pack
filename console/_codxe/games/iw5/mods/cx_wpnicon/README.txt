cx_wpnicon: a weapon icon example for CodXe IW5
===============================================

Part of the CodXe IW5 Starter Pack (Call of Duty: Modern Warfare 3, Xbox 360,
title update 24). Off until you turn it on.

What it does
------------
Adds a new weapon, iw5_cxicon_mp: a copy of the game's ACR 6.8 weapon file
with its own HUD and kill icon, the material hud_icon_cx_wpnicon and its
picture cx_wpnicon (a light grey carbine with a dark edge). The script
scripts/cx_wpnicon.gsc gives you the weapon 1 second after each spawn in
place of the one you hold.

Turn it on
----------
Add "cx_wpnicon" to "base_mods" in _codxe\games\iw5\codxe.json, for example:

    {
      "base_mods": ["cxfonts", "cx_wpnicon"],
      "active_mod": "",
      "menu_theme": "codxe"
    }

"base_mods" takes at most four mod folders; when two mods replace the same
asset, the one listed later wins. Restart the game after a change to
codxe.json. Turn it off: take "cx_wpnicon" out of codxe.json again.

What you should see
-------------------
In a match, 1 second after each spawn you hold an ACR 6.8 without attachments.
The weapon picture in the panel at the lower right is a light grey carbine
with a dark edge, muzzle to the left. Kill a player with it: the kill feed
line shows the same carbine between the two names, muzzle to the right (toward
the victim), like the game's own guns. Sounds and animations are the ACR's. A
short moment without a weapon right after the spawn is normal.

Change it and build it again
----------------------------
The source is in the folder source\cx_wpnicon of the Starter Pack zip:

    zone.txt                                the material, the weapon, the script
    assets\weapons\iw5_cxicon_mp            the weapon file; hudIcon,
                                            ammoCounterIcon and killIcon name
                                            hud_icon_cx_wpnicon
    assets\materials\hud_icon_cx_wpnicon.json   the icon material (2d technique)
    assets\images\cx_wpnicon.xbox360.img     the picture, converted for the Xbox
    scripts\cx_wpnicon.gsc                  gives the weapon
    build.py                                builds the script, links mod.ff, checks it

You need Python 3, OpenAssetTools IW5 Xbox 360 (the oat-xenon zip) and
two zone files copied from your own console's game folder: common_mp.ff and
code_post_gfx_mp.ff (the Linker loads them, so the game's assets the mod uses
become references instead of copies). Then, in source\cx_wpnicon:

    python build.py --oat <folder with Linker.exe> --zones <folder with the two .ff> --gsc-tool <gsc-tool.exe>

build.py links mod.ff with the pack's tools\zone\link_mod.py, lists it
again and stops unless it holds exactly the assets of zone.txt (and the ones
named in build.py). The result is build\console\mods\cx_wpnicon\mod.ff.

The script is built by the pack's tools\build_script.py (gsc-tool 1.4.10, then
the vector fix), so the build also needs --gsc-tool <gsc-tool.exe>
(https://github.com/xensik/gsc-tool).

make_icon.py draws the picture and converts it (python make_icon.py --oat
<OpenAssetTools folder>). Draw a HUD icon with the muzzle to the LEFT, as the
game's are: the weapon file keeps the ACR's flipKillIcon 1, which mirrors the
icon in the kill feed so the muzzle points at the victim.

For your own picture: make a DDS (python tools\images\make_dds.py convert
my_icon.png my_icon.dds --format DXT5 --size 128x128), convert it with
XenonImageConverter from the OpenAssetTools folder, and name it in the
material's "image" field.

Licence
-------
The build script and this text were made for this Starter Pack by XeCLI and
may be copied, changed and used in your own mods without asking. The weapon
file is the game's ACR 6.8 file with the three icon fields changed; the
picture (drawn by make_icon.py from shapes) and the material were made for
this pack.

Call of Duty: Modern Warfare 3 is a game by Infinity Ward and Activision.
