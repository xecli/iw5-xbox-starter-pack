cx_vehicle: a vehicle example for CodXe IW5
===========================================

Part of the CodXe IW5 Starter Pack (Call of Duty: Modern Warfare 3, Xbox 360,
title update 24). Off until you turn it on.

What it does
------------
The Assault Drone killstreak drives and turns about four times as fast.
Nothing else changes: its gun, its health and the time it lasts stay as
they are.

The mod carries the game's vehicle file of the Assault Drone,
remote_ugv_mp, in its mod.ff under the stock name, so the game uses it in
place of its own. Five values are four times the game's: topSpeed (10 to
40), accel (15 to 60), rotRate (120 to 480), rotAccel (360 to 1440) and
reverseSpeed (10 to 40).

Turn it on
----------
Add "cx_vehicle" to "base_mods" in _codxe\games\iw5\codxe.json, for example:

    {
      "base_mods": ["cxfonts", "cx_vehicle"],
      "active_mod": "",
      "menu_theme": "codxe"
    }

With Bot Warfare: "base_mods": ["cxfonts", "bot_warfare", "cx_vehicle"].
"base_mods" takes at most four mod folders. Restart the game after a change
to codxe.json. Turn it off: take "cx_vehicle" out of codxe.json again.

Do not load it together with another mod that replaces the remote_ugv_mp
vehicle: the mod listed later in codxe.json wins.

What you see
------------
Put the Assault Drone in your Assault strike package (Create a Class,
Strike Package, Assault; signed in to Xbox Live). In a match (Private
Match, System Link or Split Screen) earn it with 10 kills, call it in and
drive it. The drone drives off at about four times its usual speed and
turns about four times as fast.

Change it and build it again
----------------------------
The source is in the folder source\cx_vehicle of the Starter Pack zip:

    zone.txt                    one line: vehicle,remote_ugv_mp
    assets\vehicles\remote_ugv_mp
                                the game's vehicle file, five values changed
    build.py                    links mod.ff and checks it

The vehicle file is one long line of key\value pairs after the word
VEHICLEFILE: the type (tank), speeds and turn rates, suspension, camera,
sounds and the minimap icons. Change a value, then, in source\cx_vehicle:

    python build.py --oat <folder with Linker.exe> --zones <folder with the two .ff>

You need Python 3, OpenAssetTools IW5 Xbox 360 (the oat-xenon zip from its
Releases page) and two zone files copied from your own console's game folder:
common_mp.ff and code_post_gfx_mp.ff (the Linker loads them, so the sounds,
minimap icons and physics the vehicle names become references instead of
copies). build.py unpacks the new mod.ff again and stops unless the vehicle
reads back as written and holds the values named in build.py (change them
there too). The result is build\console\mods\cx_vehicle\mod.ff: copy it to
_codxe\games\iw5\mods\cx_vehicle\ on the console and restart the game.

Good to know
------------
- This vehicle file was tested on the console, inside a combined test mod
  with other changes. In that test the Assault Drone cost 2 kills (a
  changed killstreak table, as in cx_killstreaks); with this example alone
  it costs the usual 10.
- Change the values a little at a time and try each change in a match.
- The other killstreak vehicles (helicopters, the Osprey, the Remote UAV)
  have their own vehicle files under vehicles\ in common_mp.ff. They take
  the same route; only the Assault Drone has been tried on the console.

Licence
-------
vehicles/remote_ugv_mp is an asset of Call of Duty: Modern Warfare 3
(Infinity Ward, Activision), unpacked with OpenAssetTools, with five values
changed; it is here only so the example can be built and is of no use
without the game. The build script and this text were written for this
Starter Pack by XeCLI and may be copied, changed and used in your own mods
without asking.
