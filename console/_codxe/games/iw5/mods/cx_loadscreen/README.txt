cx_loadscreen: a new loading screen for Dome, for CodXe IW5
===========================================================

Part of the CodXe IW5 Starter Pack (Call of Duty: Modern Warfare 3, Xbox 360,
title update 24). Off until you turn it on.

What it does
------------
One loose picture, images\loadscreen_mp_dome.dds, replaces the loading
screen of the stock map Dome. It was drawn for this example (no photo, no
game art): a dusk sky over a dark plain, a dome of thin gold lines on the
horizon and the map name DOME.

Turn it on
----------
It is already in _codxe\games\iw5\mods\; add "cx_loadscreen" to
"base_mods" in _codxe\games\iw5\codxe.json, for example:

    {
      "base_mods": ["cxfonts", "cx_loadscreen"],
      "active_mod": "",
      "menu_theme": "codxe"
    }

"base_mods" takes at most four mod folders. Restart the game after a change
to codxe.json. Turn it off: take "cx_loadscreen" out of codxe.json again.

What you should see
-------------------
Start a match on Dome. While it loads, the screen shows a dark blue sky with
small stars fading to orange at the horizon, a dome of gold lines on the
right, the word DOME in large cream letters on the left with a thin orange
line under it. The game draws its own map name, tip and
progress bar over the lower part as usual. Other maps keep their loading
screens.

The file is one of the 256 loose pictures the game can use per launch,
counted over every mod and the images folder.

Make your own
-------------
A loading screen is replaced only as a loose file: the game draws it from the
map's _load zone before a mod.ff picture of the same name is reached. Make a
1280 x 720 DXT1 picture with one level, named loadscreen_<map>.dds:

    python tools\images\make_dds.py convert my.png images\loadscreen_mp_dome.dds --format DXT1 --size 1280x720 --levels 1

Licence
-------
The picture and make_loadscreen.py were made for this Starter Pack by XeCLI.
They and this text may be copied, changed and used in your own mods without
asking.
