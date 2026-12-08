cx_weaponsounds: a weapon and footstep sound example for CodXe IW5
==================================================================

Part of the CodXe IW5 Starter Pack (Call of Duty: Modern Warfare 3, Xbox 360,
title update 24). Off until you turn it on.

What it does
------------
Replaces the sounds you hear from yourself. The player fire sound of the 45
stock weapons (aliases weap_<gun>_fire_plr) plays a short falling electronic
"zap". The 356 player footstep aliases play a short high "tick":

- steps when you run, walk, sprint and crawl
  (step_<run, walk, sprint, prone>_plr_<surface>)
- the quiet steps of a slow walk or crouch (qstep_..._plr_<surface>)
- the scrape when a sprint stops (Step_scrape_plr_<surface>)
- landing after a jump or fall (Land_plr, qLand_plr, land_plr, qland_plr)

Both sounds are synthesised tones. Each alias row starts from the game's row
(volume, distance, mixer group); the sound file and the falloff curve are
new.

Turn it on
----------
Add "cx_weaponsounds" to "base_mods" in _codxe\games\iw5\codxe.json, for
example:

    {
      "base_mods": ["cxfonts", "cx_weaponsounds"],
      "active_mod": "",
      "menu_theme": "codxe"
    }

"base_mods" takes at most four mod folders; when two mods replace the same
asset, the one listed later wins. Restart the game after a change to
codxe.json. Turn it off: take "cx_weaponsounds" out of codxe.json again.

What you should see
-------------------
In a match, fire a gun without a suppressor: each shot is the zap. Walk, run
and sprint, then walk again right after the sprint, crouch-walk, jump and land:
every step and landing is the tick, on every surface. Other players'
gunfire and footsteps, and suppressed guns, keep their own sounds (other
aliases).

Do not load it together with another mod that replaces these aliases.

Change it and build it again
----------------------------
The source is in the folder source\cx_weaponsounds of the Starter Pack zip:

    zone.txt                          the curve and the 401 aliases
    assets\soundaliases\*.csv         one alias row per file
    assets\soundaliases\cx_weaponsounds_curve.vfcurve   the falloff curve
    assets\sound\cx_weaponsounds\zap.xma, tick.xma      the two sounds (XMA)
    build.py                          links mod.ff and checks it

You need Python 3, OpenAssetTools IW5 Xbox 360 (the oat-xenon zip) and
two zone files copied from your own console's game folder: common_mp.ff and
code_post_gfx_mp.ff (the Linker loads them, so the game's assets the mod uses
become references instead of copies). Then, in source\cx_weaponsounds:

    python build.py --oat <folder with Linker.exe> --zones <folder with the two .ff>

build.py links mod.ff with the pack's tools\zone\link_mod.py, lists it
again and stops unless it holds exactly the assets of zone.txt (and the ones
named in build.py). The result is build\console\mods\cx_weaponsounds\mod.ff.

For your own sound you need xma2encode from the Xbox 360 SDK (not included,
not a public download): xma2encode my.wav /TargetFile zap.xma /BlockSize 2.

Licence
-------
The build script and this text were made for this Starter Pack by XeCLI and
may be copied, changed and used in your own mods without asking. The two
sounds were made for this pack; the alias rows start from the game's rows.

Call of Duty: Modern Warfare 3 is a game by Infinity Ward and Activision.
