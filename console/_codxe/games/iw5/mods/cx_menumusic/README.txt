cx_menumusic: a menu music example for CodXe IW5
================================================

Part of the CodXe IW5 Starter Pack (Call of Duty: Modern Warfare 3, Xbox 360,
title update 24). Off until you turn it on.

What it does
------------
Replaces the main menu music (alias music_mainmenu_mp) by a soft looping
4-note rising arpeggio that repeats every 4.8 seconds, a synthesised tone.
The game streams its menu music from the disc; OpenAssetTools writes no
streamed sounds, so the alias here plays a loaded sound from mod.ff instead,
looping.

Turn it on
----------
Add "cx_menumusic" to "base_mods" in _codxe\games\iw5\codxe.json, for example:

    {
      "base_mods": ["cxfonts", "cx_menumusic"],
      "active_mod": "",
      "menu_theme": "codxe"
    }

"base_mods" takes at most four mod folders; when two mods replace the same
asset, the one listed later wins. Restart the game after a change to
codxe.json. Turn it off: take "cx_menumusic" out of codxe.json again.

What you should see
-------------------
The main menu plays the arpeggio. The menu music starts before the mods are
loaded, so the first time the game starts you may hear the stock music;
the arpeggio plays after you come back to the main menu (from a match or a
lobby).

Change it and build it again
----------------------------
The source is in the folder source\cx_menumusic of the Starter Pack zip:

    zone.txt                                    the curve and the alias
    assets\soundaliases\music_mainmenu_mp.csv    the alias row
    assets\soundaliases\cx_menumusic_curve.vfcurve   the falloff curve
    assets\sound\cx_menumusic\music.xma         the music (XMA)
    build.py                                    links mod.ff and checks it

You need Python 3, OpenAssetTools IW5 Xbox 360 (the oat-xenon zip) and
two zone files copied from your own console's game folder: common_mp.ff and
code_post_gfx_mp.ff (the Linker loads them, so the game's assets the mod uses
become references instead of copies). Then, in source\cx_menumusic:

    python build.py --oat <folder with Linker.exe> --zones <folder with the two .ff>

build.py links mod.ff with the pack's tools\zone\link_mod.py, lists it
again and stops unless it holds exactly the assets of zone.txt (and the ones
named in build.py). The result is build\console\mods\cx_menumusic\mod.ff.

For your own music you need xma2encode from the Xbox 360 SDK (not included,
not a public download), with /BlockSize 2 and a loop.

Licence
-------
The build script and this text were made for this Starter Pack by XeCLI and
may be copied, changed and used in your own mods without asking. The music
was made for this pack; the alias row starts from the game's row.

Call of Duty: Modern Warfare 3 is a game by Infinity Ward and Activision.
