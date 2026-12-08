cx_stockscript: a stock script replacement example for CodXe IW5
================================================================

Part of the CodXe IW5 Starter Pack (Call of Duty: Modern Warfare 3, Xbox 360,
title update 24). Off until you turn it on.

What it does
------------
The game runs this mod's copy of its Team Deathmatch script,
maps/mp/gametypes/war, instead of its own. The copy is the game's script
with one addition: at every spawn in Team Deathmatch a bold line in the
middle of the screen reads

    Team Deathmatch script replaced by cx_stockscript

The rules of the mode do not change. Other modes are not touched.

cx_hello adds a new script next to the game's; this example replaces one of
the game's scripts under its own name, which is how a mod changes how a
stock mode plays.

Turn it on
----------
Add "cx_stockscript" to "base_mods" in _codxe\games\iw5\codxe.json, for
example:

    {
      "base_mods": ["cxfonts", "cx_stockscript"],
      "active_mod": "",
      "menu_theme": "codxe"
    }

With Bot Warfare: "base_mods": ["cxfonts", "bot_warfare", "cx_stockscript"].
"base_mods" takes at most four mod folders. Restart the game after a change
to codxe.json. Turn it off: take "cx_stockscript" out of codxe.json again.

Do not load it together with another mod that replaces the Team Deathmatch
script: the mod listed later in codxe.json wins.

What you see
------------
Start a Team Deathmatch match (Private Match, System Link or Split Screen,
any map). Each time you spawn, the bold line above shows in the middle of
the screen for a few seconds. In any other mode nothing changes.

Change it and build it again
----------------------------
The source is in the folder source\cx_stockscript of the Starter Pack zip:

    scripts\maps\mp\gametypes\war.gsc   the game's script with the change
    build.py                            compiles the script, fixes its vector
                                        constants, links mod.ff and checks it
    fix_vectors.py                      the vector constant fix (as in cx_hello)

You need:
- Python 3 (python.org)
- gsc-tool 1.4.10 by xensik, the script compiler
  (https://github.com/xensik/gsc-tool/releases)
- OpenAssetTools IW5 Xbox 360 (the oat-xenon zip from its Releases page)

Then, in source\cx_stockscript:

    python build.py --gsc-tool <path of gsc-tool.exe> --oat <folder with Linker.exe>

build.py unpacks the new mod.ff, decompiles the script in it and stops
unless it is the script it compiled. The new file is build\mod.ff: copy it
over mods\cx_stockscript\mod.ff on the console and restart the game.

The change is one call near the top of onstartgametype() and the two
functions at the end of the file, each marked with a "cx_stockscript"
comment. Everything else is the game's script as gsc-tool decompiles it.

To replace another stock script:
- Unlink the game's zone that holds it (common_mp.ff for the mode scripts)
  with the OpenAssetTools Unlinker. The script is a .gscbin file at its game
  path. Put "GSC" and a zero byte in place of its name and the zero byte
  after it, then decompile it:
      gsc-tool -m decomp -g iw5 -s xb2 <name>.gscbin
- Edit the .gsc, compile it, run fix_vectors.py, and link it with the line
  "scriptfile,<its game path>" (for example scriptfile,maps/mp/gametypes/dm).
  Many of the game's scripts have numbers for names (scriptfile,317).
- In mod.ff the script may be longer than the game's. A loose
  <name>.gscbin file in the mod folder also replaces a stock script, but
  only when it is no longer than the game's.
- Function names gsc-tool does not know are written as their numbers
  (_id_XXXX); keep them as they are.

Licence
-------
war.gsc is a script of Call of Duty: Modern Warfare 3 (Infinity Ward,
Activision), decompiled with gsc-tool, with the change above; it is here only
so the example can be built and is of no use without the game. The change,
build.py and this text were written for this Starter Pack by XeCLI and may be
copied, changed and used in your own mods without asking. fix_vectors.py
comes from the IW5 Xbox Script Collection.
