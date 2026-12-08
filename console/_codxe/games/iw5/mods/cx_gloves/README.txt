cx_gloves: a glove reskin as loose files, for CodXe IW5
=======================================================

Part of the CodXe IW5 Starter Pack (Call of Duty: Modern Warfare 3, Xbox 360,
title update 24). Off until you turn it on.

What it does
------------
Turns three gloves of the first-person hands into matte coyote tan suede: a
picture drawn for this example replaces their colour maps, and an even, low
specular map replaces their specular maps so they do not shine. The model and
material stay the game's; only the pictures change.

    images\viewmodel_delta_glove_col.dds              Delta Force gloves, colour
    images\viewmodel_rissian_glove_col.dds            Spetsnaz gloves (the game's spelling), colour
    images\viewmodel_ghillie_desert_glove_col.dds     desert ghillie (sniper) gloves, colour
    images\~viewmodel_delta_glove_spc-rg~bc20b282.dds Delta Force gloves, specular
    images\~viewmodel_rissian_glove_spc-~6a69ac74.dds Spetsnaz gloves, specular
    images\~viewmodel_ghillie_glove_spc-~fba37a81.dds ghillie gloves, specular

The colour maps are 1024 x 1024 DXT1 and the specular maps 1024 x 1024 DXT5,
all with 11 levels, like the game's. A specular map's colour is how strong
the highlight is and its alpha how sharp; here both are low. The names of
the specular maps, with "~" and a hash, are the game's own image names (the
glove material names them). The game streams the levels of big pictures
separately, so a replacement must have every level, or the stock picture
shows at some distances.

Turn it on
----------
It is already in _codxe\games\iw5\mods\; add "cx_gloves" to "base_mods" in
_codxe\games\iw5\codxe.json, for example:

    {
      "base_mods": ["cxfonts", "cx_gloves"],
      "active_mod": "",
      "menu_theme": "codxe"
    }

"base_mods" takes at most four mod folders. Restart the game after a change
to codxe.json. Turn it off: take "cx_gloves" out of codxe.json again.

What you should see
-------------------
In a match on Dome, look at your hands with a class whose hands are the Delta
Force, Spetsnaz or desert ghillie ones: the gloves are an even tan suede with
no shine, also when you turn toward a light. Sleeves and other hands keep
their colours.

The six files are 6 of the 256 loose pictures the game can use per launch,
counted over every mod and the images folder.

Make your own
-------------
make_gloves.py draws both pictures and writes the six files with the pack's
tools\images\make_dds.py (needs numpy and Pillow). For another texture:
unpack a map's .ff with the OpenAssetTools Unlinker, find the colour map of
the model (its material names it), and write your picture with the same name,
size, format and levels:

    python tools\images\make_dds.py convert my.png images\<name>.dds --match <unpacked>\images\<name>.dds

Licence
-------
The picture and make_gloves.py were made for this Starter Pack by XeCLI. They
and this text may be copied, changed and used in your own mods without
asking. The file names are the game's picture names.
