cx_anim_newname: a new animation name example for CodXe IW5
===========================================================

Part of the CodXe IW5 Starter Pack (Call of Duty: Modern Warfare 3, Xbox 360,
title update 24). Off until you turn it on.

What it does
------------
Adds a third-person animation under a new name, pb_cx_sprint_smg_right, and
makes the game use it for sprinting with an SMG. A new name needs three
assets in mod.ff:

    xanim pb_cx_sprint_smg_right    the animation: the game's pb_sprint_smg
                                    with the upper body leaning 30 degrees
                                    to the RIGHT and the head turned right
    animtrees/multiplayer.atr       the player animation tree, with the new
                                    name added after pb_sprint_smg
    mp/playeranim.script            the player animation script; its SMG
                                    sprint line plays the new name

Both rawfiles are the game's files with only those lines changed.

Turn it on
----------
Add "cx_anim_newname" to "base_mods" in _codxe\games\iw5\codxe.json, for
example:

    {
      "base_mods": ["cxfonts", "cx_anim_newname"],
      "active_mod": "",
      "menu_theme": "codxe"
    }

"base_mods" takes at most four mod folders; when two mods replace the same
asset, the one listed later wins. Restart the game after a change to
codxe.json. Turn it off: take "cx_anim_newname" out of codxe.json again.

What you should see
-------------------
Watch bots sprinting with an SMG (MP5, UMP45, PP90M1, P90, PM-9, MP7): they
lean to their right with the head turned right. Sprints with other weapons
look as usual. Your own first-person view does not change.

If the game stops at a map load with "unknown player animation" or "not
defined in anim tree", the script names an animation that is not in the
tree: check both files.

Do not load it together with cx_anim_sprint or any other mod that replaces
animtrees/multiplayer.atr or mp/playeranim.script.

Change it and build it again
----------------------------
The source is in the folder source\cx_anim_newname of the Starter Pack zip:

    zone.txt                              the three lines (xanim, two rawfiles)
    assets\xanim\pb_cx_sprint_smg_right   the new animation
    assets\animtrees\multiplayer.atr      the tree (line 306 is new)
    assets\mp\playeranim.script           the script (line 1350 names it)
    build.py                              links mod.ff and checks it

You need Python 3, OpenAssetTools IW5 Xbox 360 (the oat-xenon zip) and
two zone files copied from your own console's game folder: common_mp.ff and
code_post_gfx_mp.ff (the Linker loads them, so the game's assets the mod uses
become references instead of copies). Then, in source\cx_anim_newname:

    python build.py --oat <folder with Linker.exe> --zones <folder with the two .ff>

build.py links mod.ff with the pack's tools\zone\link_mod.py, lists it
again and stops unless it holds exactly the assets of zone.txt (and the ones
named in build.py). The result is build\console\mods\cx_anim_newname\mod.ff.

Keep the rawfiles' line ends (CR LF) as they are.

Licence
-------
The build script and this text were made for this Starter Pack by XeCLI and
may be copied, changed and used in your own mods without asking. The animation
and the two rawfiles are the game's files, changed as described.

Call of Duty: Modern Warfare 3 is a game by Infinity Ward and Activision.
