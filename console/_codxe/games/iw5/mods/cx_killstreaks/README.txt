cx_killstreaks: a killstreak table example for CodXe IW5
========================================================

Part of the CodXe IW5 Starter Pack (Call of Duty: Modern Warfare 3, Xbox 360,
title update 24). Off until you turn it on.

What it does
------------
The UAV costs 2 kills instead of 3. Nothing else changes.

The mod carries the game's killstreak table, mp/killstreaktable.csv, in its
mod.ff under the stock name, so the game uses it in place of its own. One
row is changed: the UAV row's two kill counts, 3 and 3, are now 2 and 2.

Turn it on
----------
Add "cx_killstreaks" to "base_mods" in _codxe\games\iw5\codxe.json, for
example:

    {
      "base_mods": ["cxfonts", "cx_killstreaks"],
      "active_mod": "",
      "menu_theme": "codxe"
    }

With Bot Warfare: "base_mods": ["cxfonts", "bot_warfare", "cx_killstreaks"].
"base_mods" takes at most four mod folders. Restart the game after a change
to codxe.json. Turn it off: take "cx_killstreaks" out of codxe.json again.

Do not load it together with another mod that replaces the killstreak
table: the mod listed later in codxe.json wins.

What you see
------------
- In a match (Private Match, System Link or Split Screen), with a class that
  has the UAV in its Assault strike package: the UAV is earned at your 2nd
  kill, with its usual message and sound, and again after every 2 kills
  once your streak starts over.
- Signed in to Xbox Live, in Create a Class, Strike Package, Assault: the
  UAV entry reads 2 Kills.

Known limit
-----------
The killstreak pictures on the right of the HUD can show streaks from an
earlier class, also without this mod. The streak you are given is the one
the table names.

Change it and build it again
----------------------------
The source is in the folder source\cx_killstreaks of the Starter Pack zip:

    assets\mp\killstreaktable.csv   the game's table with the UAV row changed
    build.py                        links mod.ff with OpenAssetTools and checks it

Each row is one streak: id, name, the two text keys, the kill count (twice),
then the earn message, sounds, weapon, score and pictures. Change a count,
then:

    python build.py --oat <folder with Linker.exe>

You need Python 3 and OpenAssetTools IW5 Xbox 360 (the oat-xenon zip from its
Releases page). build.py unpacks the new mod.ff again and stops unless the table
reads back as written. The result is build\console\mods\cx_killstreaks\:
copy its mod.ff to _codxe\games\iw5\mods\cx_killstreaks\ on the console and
restart the game.

Good to know:
- Give two streaks of one strike package different costs: when two cost the
  same, the game drops one of them.
- A string table replaces the stock one from mod.ff, as here. A config file
  whose name has no folder (such as default_systemlink.cfg) does not; it
  goes into the mod folder as a loose file (see cx_config).
- The whole table is replaced, so keep every other row as it is in the game.

Licence
-------
mp/killstreaktable.csv is a file of Call of Duty: Modern Warfare 3
(Infinity Ward, Activision) with one row changed; it is here only so the
example can be built and is of no use without the game. The build script and
this text were written for this Starter Pack by XeCLI and may be copied,
changed and used in your own mods without asking.
