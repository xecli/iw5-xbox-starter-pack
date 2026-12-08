cx_rain: rain on Dome, for CodXe IW5
====================================

Part of the CodXe IW5 Starter Pack (Call of Duty: Modern Warfare 3, Xbox 360,
title update 24). Off until you turn it on.

What it does
------------
Makes it rain on Dome. A new looping effect, cx_rain/rain_dome, written field
by field in an OpenAssetTools effect file, fills the air over the play area
with falling streaks. It is drawn the way the game's own rain is: each
particle is a whole block of drops (a particle cloud). Its material draws
only where the map has open sky above, so no rain falls under roofs. While
you stand outdoors, small splashes play at your feet.

Dome's own haze at the edge of the map is recoloured from sand to a wet
grey-blue, the script sets a grey fog, and two loose files finish the look:
a darker, cooler vision file (vision\mp_dome.vision) and an overcast sky
drawn for this example (images\sky_sp_af_chase_ft.dds, Dome's sky name). The
script does nothing on other maps.

Turn it on
----------
Add "cx_rain" to "base_mods" in _codxe\games\iw5\codxe.json, for example:

    {
      "base_mods": ["cxfonts", "cx_rain"],
      "active_mod": "",
      "menu_theme": "codxe"
    }

With Bot Warfare: "base_mods": ["cxfonts", "bot_warfare", "cx_rain"].
"base_mods" takes at most four mod folders. Restart the game after a change
to codxe.json. Turn it off: take "cx_rain" out of codxe.json again.

Do not load it together with:
- cx_snow: both replace the Dome vision file, the sky picture and Dome's
  edge haze, and both start their own weather on Dome;
- cx_skybox: it replaces the same sky picture, sky_sp_af_chase_ft;
- cx_examples: its mod.ff carries a Dome vision file too (the amber tint).
When two mods replace the same file, only one of them is used, so the look
would be half of each.

What you should see
-------------------
On Dome, from the start of a match: grey rain streaks falling everywhere
outdoors, leaning a little with the wind, and none inside the buildings. A
grey fog hides the far side of the map, the sky is a dark overcast cloud
deck, and the colours are cooler and flatter than usual. Standing outdoors,
you see small splashes around your feet once a second. The haze at the edge
of the map is grey-blue instead of sand. Bots get no splashes (the rain
itself is everywhere). Other maps look as usual. No rain sound is added.

The sky picture is one of the 256 loose pictures the game can use per
launch, counted over every mod and the images folder.

Change it and build it again
----------------------------
The source is in the folder source\cx_rain of the Starter Pack zip:

    zone.txt                        the effects, the material and the script
    assets\fx\cx_rain\rain_dome.json
                                    the rain
    assets\fx\cx_rain\splashes.json the splashes
    assets\fx\weather\sand_storm_mp_dome_exterior.json
                                    Dome's edge haze, recoloured
    assets\materials\cx_rain_drop_outdoor.json
                                    the drop material, drawn outdoors only
    scripts\cx_rain.gsc             starts the rain, sets the fog, plays
                                    the splashes
    loose\vision\mp_dome.vision     the vision file (goes next to mod.ff)
    loose\images\sky_sp_af_chase_ft.dds
                                    the sky (goes next to mod.ff)
    build.py                        builds the script, links mod.ff, checks
                                    it, adds the loose files

You need Python 3, OpenAssetTools IW5 Xbox 360 (the oat-xenon zip), gsc-tool
1.4.10 (https://github.com/xensik/gsc-tool) and two zone files copied from
your own console's game folder: common_mp.ff and code_post_gfx_mp.ff (the
Linker loads them, so the game's assets the mod uses become references
instead of copies). Then, in source\cx_rain:

    python build.py --oat <folder with Linker.exe> --zones <folder with the two .ff> --gsc-tool <gsc-tool.exe>

build.py builds the script with the pack's tools\build_script.py (gsc-tool,
then the vector fix), links mod.ff with tools\zone\link_mod.py, lists it
again and stops unless it holds exactly the assets of zone.txt. The result
is build\console\mods\cx_rain\: mod.ff and the two loose files. Copy that
folder to _codxe\games\iw5\mods\cx_rain\ on the console and restart the
game.

Good to know
------------
- In the effect files, colours are A, R, G, B (0 to 255) and velocities are
  in units per millisecond. In a cloud element, a visual sample's "size" is
  one drop's width and length and its "scale" the size of the whole block.
- The rain's spawn box is 4600 x 4600 units around the emitter the script
  places over Dome's centre, (200, 968, 1300). For another map, move the
  emitter and the box over its play area, and change the map name in the
  script.
- The material is the game's cloud_snowflake01 with two changes: the
  technique set particle_cloud_outdoor (draw only under open sky) and sort
  key 51. zone.txt names the technique set and the picture snowflake#0 as
  references ("techniqueset,,particle_cloud_outdoor", "image,,snowflake#0"),
  so they are not copied into mod.ff.
- The fog is the script's setexpfog line: it starts 250 units away and is
  half thick at 1600. It is set at the start and again at each of your
  spawns.
- The sky is a cube DDS: six square faces, 1024 x 1024, DXT1, 11 levels each,
  the same as the game's sky. Every level holds the same picture. Another
  cube of the same size, format and levels under the same name replaces it.

Licence
-------
cx_rain was made for this Starter Pack by XeCLI: the rain and splash
effects, the vision values, the fog, the script and the sky. The sky picture
was drawn by a script from layered noise (no photo, no game art). Dome's
edge haze effect (fx weather/sand_storm_mp_dome_exterior) and the material
cloud_snowflake01 the drop material is made from are assets of Call of Duty:
Modern Warfare 3 (Infinity Ward, Activision), unpacked with OpenAssetTools,
with the colours (haze) and the technique set and sort key (material)
changed; they are here only so the example can be built and are of no use
without the game. Everything else, the build script and this text may be
copied, changed and used in your own mods without asking.
