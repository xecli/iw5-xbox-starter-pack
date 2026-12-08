cx_camos: a camo set of three patterns, for CodXe IW5
=====================================================

Part of the CodXe IW5 Starter Pack (Call of Duty: Modern Warfare 3, Xbox 360,
title update 24). Off until you turn it on.

What it does
------------
A camo set replaces the patterns, names and descriptions of camo rows for
every weapon at once. This one has three patterns drawn for this pack:

- Row 1 (classic): BASALT, grey and charcoal digital
- Row 2 (snow): TIDEWATER, blue-green woodland blotches on sand
- Row 3 (multi): EMBER, black tiger stripes over rust and orange

The other camo rows keep the game's camos. Classes keep saving the same 13
camos; nothing in your saved data changes.

Turn it on
----------
The set is in _codxe\games\iw5\camos\cx_camos\ (camo sets go in camos\, not
in mods\). Set "camo_set" in _codxe\games\iw5\codxe.json:

    {
      "base_mods": ["cxfonts"],
      "active_mod": "",
      "menu_theme": "codxe",
      "camo_set": "cx_camos"
    }

Restart the game after a change to codxe.json. Turn it off: set "camo_set"
back to "".

What you should see
-------------------
Signed in to Xbox Live, Private Match > Create a Class > a primary weapon >
Camo: rows 1-3 are named BASALT, TIDEWATER and EMBER, with their patterns
in the swatches and in the band behind the weapon. A gun with EMBER shows the
black tiger stripes over orange in a match.

Make your own
-------------
camos.json lists the rows; per camo the set holds three pictures:

    weapon_camo_<camo>.dds           the pattern, 128 x 128 DXT1, 8 levels
    weapon_camo_menu_<camo>_sm.dds   the menu swatch, 128 x 128 DXT5, 1 level
    weapon_camo_menu_<camo>.dds      the Create-a-Class band, 408 x 152 DXT5, 1 level

Make them with python tools\images\make_dds.py convert (--format, --size,
--levels). The CodXe IW5 documentation (iw5.md, "Camo sets") describes every
field of camos.json.

Licence
-------
The patterns and texts were made for this Starter Pack by XeCLI. They and
this text may be copied, changed and used in your own mods without asking.
