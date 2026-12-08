cx_icons: menu and HUD pictures as loose files, for CodXe IW5
=============================================================

Part of the CodXe IW5 Starter Pack (Call of Duty: Modern Warfare 3, Xbox 360,
title update 24). Off until you turn it on.

What it does
------------
27 loose pictures in images\, each named after a picture of the game and of
the same size, format and number of levels:

- cardicon_dogtags_1: the default emblem (dog tags) is a compass rose badge
- iw5_cardtitle_camo_classic: the default title is a grey digital camo band
- iw5_prestige_1 to 3: bronze discs with 1-3 chevrons
- iw5_prestige_4 to 6: silver shields with 1-3 stars
- iw5_prestige_7 to 9: gold eight-point stars with 1-3 pips
- iw5_prestige_10: a winged platinum star
- master_prestige_01 to 07 (prestige 11-17): crimson diamonds, 1-7 stars
- master_prestige_08 to 10 (prestige 18-20): onyx hexagons, 1-3 ruby gems
- scope_overlay_iw5_720 (sniper scopes): a mil-dot cross
- scope_overlay_iw5_svd_720 (Dragunov): a chevron with stadia lines
- scope_overlay_m40a3_720 (M40): a duplex cross with drop marks
- damage_feedback: the hit marker is four white ticks
- compass_map_mp_dome: the minimap of Dome is a blue plan of the map

Turn it on
----------
Add "cx_icons" to "base_mods" in _codxe\games\iw5\codxe.json, for example:

    {
      "base_mods": ["cxfonts", "cx_icons"],
      "active_mod": "",
      "menu_theme": "codxe"
    }

"base_mods" takes at most four mod folders. Restart the game after a change
to codxe.json. Turn it off: take "cx_icons" out of codxe.json again.

What you should see
-------------------
- Barracks > Customize Calling Card (signed in to Xbox Live): the default
  emblem is a green compass rose badge; the first title is a grey digital
  camo band in a steel frame.
- In a match, the scoreboard (Back): the new prestige icons (bronze, silver,
  gold, winged platinum, crimson diamonds, onyx hexagons).
- On Dome: the minimap is a dark blue grid with the play area in lighter
  blue and the walls in pale lines.
- Hit a player: the hit marker is four white ticks with a dark edge.
- Aim down the scope of a sniper rifle: a black tube around a clear lens
  with the new reticle.

The game uses at most 256 loose pictures per launch, counted over every mod
and the images folder. This mod uses 27 of them; codxe.log says "not used:
over the 256-image limit" for the ones past 256.

Make your own
-------------
A loose picture replaces the game's picture of the same name when it has the
same width, height, format and number of levels. To find those, unpack the
zone that holds the picture (common_mp.ff, ui_mp.ff or a map's .ff) with the
OpenAssetTools Unlinker and run:

    python tools\images\make_dds.py info <unpacked>\images\<name>.dds
    python tools\images\make_dds.py convert my.png images\<name>.dds --match <unpacked>\images\<name>.dds

"refused" next to a picture's name in codxe.log means the file does not match
the game's picture (size, format or levels).

Licence
-------
The pictures were drawn for this Starter Pack by XeCLI with make_art.py
(shapes and noise, no picture of the game; the Dome plan takes only the
outline of the play area from the stock minimap). They and this text may be
copied, changed and used in your own mods without asking. The file names are
the game's picture names. Call of Duty: Modern Warfare 3 is a game by Infinity
Ward and Activision.
