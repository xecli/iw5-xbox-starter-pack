cx_anim_sprint: a third-person animation example for CodXe IW5
==============================================================

Part of the CodXe IW5 Starter Pack (Call of Duty: Modern Warfare 3, Xbox 360,
title update 24). Off until you turn it on.

What it does
------------
Replaces seven third-person sprint animations by their names: pb_sprint,
pb_sprint_assault, pb_sprint_smg, pb_sprint_lmg, pb_sprint_sniper,
pb_sprint_shotgun and pb_sprint_pistol. Each is the game's animation with a
pose change: the upper body leans 30 degrees to the left and the head turns
45 degrees left. The movement data (how far the body travels) is the game's,
unchanged, so sprint speed and foot placement stay as they were.

Turn it on
----------
Add "cx_anim_sprint" to "base_mods" in _codxe\games\iw5\codxe.json, for example:

    {
      "base_mods": ["cxfonts", "cx_anim_sprint"],
      "active_mod": "",
      "menu_theme": "codxe"
    }

"base_mods" takes at most four mod folders; when two mods replace the same
asset, the one listed later wins. Restart the game after a change to
codxe.json. Turn it off: take "cx_anim_sprint" out of codxe.json again.

What you should see
-------------------
Watch other players or bots sprint, with any weapon: they lean to their
left with the head turned left. Running, walking and standing look as
usual. Your own first-person view does not change.

Do not load it together with cx_anim_newname: that mod plays a new
animation for SMG sprints in place of pb_sprint_smg.

Change it and build it again
----------------------------
The source is in the folder source\cx_anim_sprint of the Starter Pack zip:

    zone.txt              the seven xanim lines
    assets\xanim\pb_*     the seven animations (compiled form)
    build.py              links mod.ff and checks it

You need Python 3, OpenAssetTools IW5 Xbox 360 (the oat-xenon zip) and
two zone files copied from your own console's game folder: common_mp.ff and
code_post_gfx_mp.ff (the Linker loads them, so the game's assets the mod uses
become references instead of copies). Then, in source\cx_anim_sprint:

    python build.py --oat <folder with Linker.exe> --zones <folder with the two .ff>

build.py links mod.ff with the pack's tools\zone\link_mod.py, lists it
again and stops unless it holds exactly the assets of zone.txt (and the ones
named in build.py). The result is build\console\mods\cx_anim_sprint\mod.ff.

Deaths, ladders and other third-person animations are replaced the same way,
by their stock names. Keep the stock movement data of an animation you edit,
or the body slides. The pack's tools\anim folder reads, edits and writes
these files (see tools\README.md).

Licence
-------
The build script and this text were made for this Starter Pack by XeCLI and
may be copied, changed and used in your own mods without asking. The
animations in assets\xanim are the game's, with the pose changed.

Call of Duty: Modern Warfare 3 is a game by Infinity Ward and Activision.
