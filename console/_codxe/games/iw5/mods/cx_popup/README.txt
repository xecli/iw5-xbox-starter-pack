cx_popup: a new menu example for CodXe IW5
==========================================

Part of the CodXe IW5 Starter Pack (Call of Duty: Modern Warfare 3, Xbox 360,
title update 24). Off until you turn it on.

What it does
------------
Adds a new menu, cx_popup, and opens it from a script. The menu is a copy of
the layout of the game's End Game popup under the new name, titled "Hello from
a script menu", with two buttons, CLOSE (A) and CLOSE (B), that only
close it. A menu is found by name only when a menu list loads it, so the
game's list ui_mp/scriptmenus/popup_leavegame.menu comes along with one
loadMenu line added. The script scripts/cx_popup.gsc opens the menu once, 3
seconds after your first spawn.

Turn it on
----------
Add "cx_popup" to "base_mods" in _codxe\games\iw5\codxe.json, for example:

    {
      "base_mods": ["cxfonts", "cx_popup"],
      "active_mod": "",
      "menu_theme": "codxe"
    }

"base_mods" takes at most four mod folders; when two mods replace the same
asset, the one listed later wins. Restart the game after a change to
codxe.json. Turn it off: take "cx_popup" out of codxe.json again.

What you should see
-------------------
In a match, 3 seconds after your first spawn, the popup opens in the middle
of the screen. CLOSE (A) or B closes it and the match goes on. The game's own
End Game popup (pause menu, as host) still opens with its usual text.

Do not load it together with another mod that replaces
ui_mp/scriptmenus/popup_leavegame.menu or one of its menus.

Change it and build it again
----------------------------
The source is in the folder source\cx_popup of the Starter Pack zip:

    zone.txt                                        the menu list and the script
    assets\ui_mp\scriptmenus\popup_leavegame.menu   the game's menu list, line 1766 added
    assets\ui_mp\scriptmenus\cx_popup.menu          the new menu
    scripts\cx_popup.gsc                            opens it
    build.py                                        builds the script, links mod.ff, checks it

You need Python 3, OpenAssetTools IW5 Xbox 360 (the oat-xenon zip) and
two zone files copied from your own console's game folder: common_mp.ff and
code_post_gfx_mp.ff (the Linker loads them, so the game's assets the mod uses
become references instead of copies). Then, in source\cx_popup:

    python build.py --oat <folder with Linker.exe> --zones <folder with the two .ff> --gsc-tool <gsc-tool.exe>

build.py links mod.ff with the pack's tools\zone\link_mod.py, lists it
again and stops unless it holds exactly the assets of zone.txt (and the ones
named in build.py). The result is build\console\mods\cx_popup\mod.ff.

The script is built by the pack's tools\build_script.py (gsc-tool 1.4.10, then
the vector fix), so the build also needs --gsc-tool <gsc-tool.exe>
(https://github.com/xensik/gsc-tool).
build.py passes --menu-permissive to the Linker: menu files unpacked from the
game can hold expressions its strict menu parser refuses.

Licence
-------
The build script and this text were made for this Starter Pack by XeCLI and
may be copied, changed and used in your own mods without asking. The menu list
and the menu layout are the game's files, changed as described.

Call of Duty: Modern Warfare 3 is a game by Infinity Ward and Activision.
