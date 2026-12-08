cx_hudmenu: a HUD menu example for CodXe IW5
============================================

Part of the CodXe IW5 Starter Pack (Call of Duty: Modern Warfare 3, Xbox 360,
title update 24). Off until you turn it on.

What it does
------------
Replaces the in-game HUD menu list ui_mp/hud_720.txt and the 27 menus it
loads, from mod.ff. They are the game's own menus with one change: every
colour of the weapon panel (menu weaponbar_hd) is amber.

Turn it on
----------
Add "cx_hudmenu" to "base_mods" in _codxe\games\iw5\codxe.json, for example:

    {
      "base_mods": ["cxfonts", "cx_hudmenu"],
      "active_mod": "",
      "menu_theme": "codxe"
    }

"base_mods" takes at most four mod folders; when two mods replace the same
asset, the one listed later wins. Restart the game after a change to
codxe.json. Turn it off: take "cx_hudmenu" out of codxe.json again.

What you should see
-------------------
In a match on any map, the weapon panel at the lower right (ammo count,
magazine picture, divider line, weapon name) is amber instead of white and
grey. The score bar, minimap, killstreak icons and d-pad look as usual.
Firing, reloading, switching weapons and respawning keep it amber.

Do not load it together with another mod that replaces ui_mp/hud_720.txt or
one of its menus.

Change it and build it again
----------------------------
The source is in the folder source\cx_hudmenu of the Starter Pack zip:

    zone.txt                     one line: menulist,ui_mp/hud_720.txt
    assets\ui_mp\hud_720.txt     the menu list (the game's)
    assets\ui_mp\*.menu          the 27 menus; weaponbar_hd.menu has the
                                 amber forecolor lines (1 0.74 0.24 <alpha>)
    assets\ui_mp\item_parents\   the item layout files OpenAssetTools
                                 writes next to unpacked menus
    build.py                     links mod.ff and checks it

You need Python 3, OpenAssetTools IW5 Xbox 360 (the oat-xenon zip) and
two zone files copied from your own console's game folder: common_mp.ff and
code_post_gfx_mp.ff (the Linker loads them, so the game's assets the mod uses
become references instead of copies). Then, in source\cx_hudmenu:

    python build.py --oat <folder with Linker.exe> --zones <folder with the two .ff>

build.py links mod.ff with the pack's tools\zone\link_mod.py, lists it
again and stops unless it holds exactly the assets of zone.txt (and the ones
named in build.py). The result is build\console\mods\cx_hudmenu\mod.ff.

build.py passes --menu-permissive to the Linker: menu files unpacked from the
game can hold expressions its strict menu parser refuses.

To edit other HUD menus: unpack common_mp.ff with the Unlinker, copy
ui_mp/hud_720.txt and its menus (with item_parents\) into assets\, change
the menus you want and build again.

Licence
-------
The build script and this text were made for this Starter Pack by XeCLI and
may be copied, changed and used in your own mods without asking. The menu
files in assets\ui_mp are the game's, with one colour changed.

Call of Duty: Modern Warfare 3 is a game by Infinity Ward and Activision.
