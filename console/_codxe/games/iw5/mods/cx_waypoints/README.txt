cx_waypoints: Bot Warfare waypoints for a custom map, for CodXe IW5
===================================================================

Part of the CodXe IW5 Starter Pack (Call of Duty: Modern Warfare 3, Xbox 360,
title update 24). Off until you turn it on.

What it does
------------
Bot Warfare moves bots along waypoints, read from
scriptdata\waypoints\<map>_wp.csv. The stock maps have them; a custom map has
none, so bots stand still there. This mod brings waypoints for the map of
the Starter Pack, Test Room (mp_testroom), as a loose file in a base mod:
Bot Warfare itself is not changed.

The file covers one room, a 5 x 5 grid of points 96 units apart,
each linked to its neighbours, the four corners marked "camp".

Turn it on
----------
Add "cx_waypoints" to "base_mods" in _codxe\games\iw5\codxe.json, next to
Bot Warfare, for example:

    {
      "base_mods": ["cxfonts", "bot_warfare", "cx_waypoints"],
      "active_mod": "",
      "menu_theme": "codxe"
    }

"base_mods" takes at most four mod folders. Restart the game after a change
to codxe.json. Turn it off: take "cx_waypoints" out of codxe.json again.

What you should see
-------------------
Private Match on Test Room with bots: the bots walk around the room between
spawns. The yellow line "Bot Warfare: no waypoints for this map. Bots will
not find their way." does not appear (without waypoints it appears about 15
seconds into the match).

Make your own
-------------
The file format (Bot Warfare's): the first line is the number of points,
then one line per point:

    x y z,<numbers of the linked points, space separated>,<type>,,,

Points are numbered from 0 in file order; type is stand, crouch, prone,
camp or climb. Name the file <map>_wp.csv after the map's name (the
usermaps folder name for a custom map) and put it in
scriptdata\waypoints\ of a base mod. Stand on a spot in the map and read
your position from a script (self.origin) to find the numbers.

When two loaded mods have the same file, the active mod's is used, then the
first base mod's that has it.

Licence
-------
The waypoints were made for this Starter Pack by XeCLI. They and this text
may be copied, changed and used in your own mods without asking.
