# cx_snow

## What it does

Makes it snow on Dome. A new looping effect, cx_snow/snow_dome, written field by field in an OpenAssetTools effect
file, fills the air over the play area with slow, swaying flakes, drawn as particle clouds the way the game's own
weather is. Its material draws only under open sky, so no snow falls under roofs. Dome's edge haze is recoloured cold
white-blue, the script sets a thick white fog, and two loose files finish the look: a bright, cold vision file
(`vision/mp_dome.vision`) and an original pale snow sky (`images/sky_sp_af_chase_ft.dds`, drawn by a script). The
script does nothing on other maps. Do not load it with `cx_rain`, `cx_skybox` or `cx_examples`: they replace the same
vision file or sky.

## Source

Source of the snow example: a new particle-cloud effect played by a script, a recoloured stock effect and two loose
files (`loose/`). The player README is
[`console/_codxe/games/iw5/mods/cx_snow/README.txt`](../../console/_codxe/games/iw5/mods/cx_snow/README.txt).

```
python build.py --help
```
