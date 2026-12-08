cx_hello: a script mod example for CodXe IW5
============================================

Part of the CodXe IW5 Starter Pack (Call of Duty: Modern Warfare 3,
Xbox 360, title update 24). Off until you turn it on.

What it does
------------
One new script, scripts/cx_hello, inside this folder's mod.ff. At your first
spawn in a match it shows a white line in the middle of the screen:

    Hello <your name>: cx_hello is running

and one line in the message feed at the lower left:

    cx_hello: a script mod from mod.ff, built with OpenAssetTools

Bots added by Bot Warfare get no message.

Turn it on
----------
Add "cx_hello" to "base_mods" in _codxe\games\iw5\codxe.json, for example:

    {
      "base_mods": ["cxfonts", "cx_hello"],
      "active_mod": "",
      "menu_theme": "codxe"
    }

With Bot Warfare: "base_mods": ["cxfonts", "bot_warfare", "cx_hello"].
"base_mods" takes at most four mod folders. Restart the game after a change
to codxe.json. It also works as the active mod: "active_mod": "cx_hello".

Turn it off: take "cx_hello" out of codxe.json again (the folder may stay).

How CodXe IW5 runs scripts (if you come from Plutonium)
--------------------------------------------------------
- Plutonium loads loose .gsc files from storage\iw5\scripts. CodXe IW5 runs
  new scripts only from a mod's mod.ff: every script file under scripts/ in
  mod.ff, compiled for the Xbox 360.
- At each map start it calls the script's main() and then its init() (both
  are optional), and again after a fast restart or a round switch.
- Scripts run on the host only.
- 64 scripts and 384 KB of script memory for all loaded mods together.
- codxe.log (in _codxe\games\iw5\) names each script it loads.

Change it and build it again
----------------------------
The source is in the folder source\cx_hello of the Starter Pack zip:

    scripts\cx_hello.gsc   the script (change the texts there)
    build.py               compiles the script, fixes its vector constants
                           and links mod.ff
    fix_vectors.py         the vector constant fix that build.py runs

You need:
- Python 3 (python.org)
- gsc-tool 1.4.10 by xensik, the script compiler
  (https://github.com/xensik/gsc-tool/releases)
- OpenAssetTools IW5 Xbox 360 (the oat-xenon zip from its Releases page)

Then, in source\cx_hello:

    python build.py --gsc-tool <path of gsc-tool.exe> --oat <folder with Linker.exe>

The new file is build\mod.ff. Copy it over mods\cx_hello\mod.ff on the
console and restart the game. Add more scripts next to cx_hello.gsc in
scripts\: each one becomes scripts/<file name> in mod.ff.

build.py stops with a message if a step fails. Its logs are in build\:
gsc-tool.log, fix_vectors.log, linker.log and list.log.

Good to know:
- The dvar cx_hello_message keeps its value until the game is closed, so a
  new text in main() shows after the game is started again.
- Function names gsc-tool does not know are written as their numbers
  (_func_XXXX, _id_XXXX), as in the Xbox script listings.
- Vector constants such as ( 0, 0, 50 ): gsc-tool 1.4.10 writes them in a
  way that can freeze the console, often at the first bot join. build.py
  runs fix_vectors.py on every compiled script, then runs it again with
  --check, and stops if one is left unfixed.
  fix_vectors.log lists every constant it found. If you build without
  build.py, run it yourself on each compiled script before linking:
      python fix_vectors.py <path of gsc-tool.exe> <script>.gscbin
      python fix_vectors.py --check <path of gsc-tool.exe> <script>.gscbin
  fix_vectors.py comes from the IW5 Xbox Script Collection
  (xbox/shared-tools), where its README explains the fix.

Licence
-------
cx_hello was written for this Starter Pack by XeCLI. Its script, build
script and this text may be copied, changed and used in your own mods
without asking.
