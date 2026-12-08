# cx_icons

## What it does

27 loose pictures in images\, each named after a picture of the game and of the same size, format and number of
levels:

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

## Source

Loose picture example: 27 menu and HUD pictures (emblem, title, prestige icons, scope overlays, hit marker, Dome minimap). `make_art.py` draws them at the stock size, format and level count; the Dome plan takes only the outline of the play area from the stock minimap.
The player README is [`console/_codxe/games/iw5/mods/cx_icons/README.txt`](../../console/_codxe/games/iw5/mods/cx_icons/README.txt).

```
python make_art.py --dome-minimap <Unlinker dump of mp_dome>/images/compass_map_mp_dome.dds
```
