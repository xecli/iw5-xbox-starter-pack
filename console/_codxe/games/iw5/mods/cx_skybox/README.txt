cx_skybox: a new sky for Dome as a loose file, for CodXe IW5
============================================================

Part of the CodXe IW5 Starter Pack (Call of Duty: Modern Warfare 3, Xbox 360,
title update 24). Off until you turn it on.

What it does
------------
One loose cube picture, images\sky_sp_af_chase_ft.dds, replaces the sky of
Dome (Dome uses the game's sky of that name). It is a real sky photo: a
bright midday sky with scattered clouds, from Poly Haven (CC0).

Turn it on
----------
Add "cx_skybox" to "base_mods" in _codxe\games\iw5\codxe.json, for example:

    {
      "base_mods": ["cxfonts", "cx_skybox"],
      "active_mod": "",
      "menu_theme": "codxe"
    }

"base_mods" takes at most four mod folders. Restart the game after a change
to codxe.json. Turn it off: take "cx_skybox" out of codxe.json again.

What you should see
-------------------
On Dome, look up: a deep blue sky with white cumulus clouds and a bright sun
high up; at the horizon the clouds thin out into haze. The desert mountains
of the stock sky are gone. Other maps keep their own skies, unless they use
the same sky name.

The file is one of the 256 loose pictures the game can use per launch,
counted over every mod and the images folder.

Make your own
-------------
The file is a cube DDS: six square faces, 1024 x 1024, DXT1, 11 levels each,
the same as the game's sky. Another map: unpack its .ff with the
OpenAssetTools Unlinker, find its sky picture (a cube whose name starts with
sky_), and make a cube of the same size, format and levels with that name.
python tools\images\make_dds.py info <file> prints size, format, levels and
whether a file is a cube. A cube over 8 MB is not read as a loose file.

Licence
-------
Sky photo: "Kloofendal 48d Partly Cloudy (Pure Sky)" by Greg Zaal and Jarod
Guest (sky edits), Poly Haven, CC0 1.0 (public domain):
https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky. No credit is
required; it is given anyway. The cube was made from it for this Starter Pack
by XeCLI; it and this text may be copied, changed and used without asking.
