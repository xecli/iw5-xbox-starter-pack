cx_anim_viewmodel: a first-person animation example for CodXe IW5
=================================================================

Part of the CodXe IW5 Starter Pack (Call of Duty: Modern Warfare 3, Xbox 360,
title update 24). Off until you turn it on.

What it does
------------
Replaces one first-person animation by its name: viewmodel_acr_idle, the
idle of the ACR 6.8. The file is the game's animation with one track moved
(tag_torso, the root of the arms and gun, 2 units back, 5 right, 4 down);
every other byte is the game's.

Turn it on
----------
Add "cx_anim_viewmodel" to "base_mods" in _codxe\games\iw5\codxe.json, for
example:

    {
      "base_mods": ["cxfonts", "cx_anim_viewmodel"],
      "active_mod": "",
      "menu_theme": "codxe"
    }

"base_mods" takes at most four mod folders; when two mods replace the same
asset, the one listed later wins. Restart the game after a change to
codxe.json. Turn it off: take "cx_anim_viewmodel" out of codxe.json again.

What you should see
-------------------
Take a class with the ACR 6.8 without attachments. Standing still, the gun
and arms sit lower and further right than usual and keep the idle sway.
Firing, reloading, sprinting and aiming use their own animations, so the gun
is in its usual place then and drops back when you are idle again. Other
guns are unchanged.

Change it and build it again
----------------------------
The source is in the folder source\cx_anim_viewmodel of the Starter Pack
zip:

    zone.txt                          one line: xanim,viewmodel_acr_idle
    assets\xanim\viewmodel_acr_idle   the animation (compiled form)
    build.py                          links mod.ff and checks it

You need Python 3, OpenAssetTools IW5 Xbox 360 (the oat-xenon zip) and
two zone files copied from your own console's game folder: common_mp.ff and
code_post_gfx_mp.ff (the Linker loads them, so the game's assets the mod uses
become references instead of copies). Then, in source\cx_anim_viewmodel:

    python build.py --oat <folder with Linker.exe> --zones <folder with the two .ff>

build.py links mod.ff with the pack's tools\zone\link_mod.py, lists it
again and stops unless it holds exactly the assets of zone.txt (and the ones
named in build.py). The result is build\console\mods\cx_anim_viewmodel\mod.ff.

Any first-person animation can be replaced the same way: put a file with the
stock name in assets\xanim and its name in zone.txt. The pack's tools\anim
folder reads, edits and writes these files (see tools\README.md).

Licence
-------
The build script and this text were made for this Starter Pack by XeCLI and
may be copied, changed and used in your own mods without asking. The animation
in assets\xanim is the game's, with one track moved.

Call of Duty: Modern Warfare 3 is a game by Infinity Ward and Activision.
