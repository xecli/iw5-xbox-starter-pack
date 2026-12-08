# cx_rain

## What it does

Makes it rain on Dome. A new looping effect, cx_rain/rain_dome, written field by field in an OpenAssetTools effect
file, fills the air over the play area with falling streaks, drawn as particle clouds the way the game's own rain is.
Its material draws only under open sky, so no rain falls under roofs, and small splashes play at your feet while you
stand outdoors. Dome's edge haze is recoloured wet grey-blue, the script sets a grey fog, and two loose files finish
the look: a darker, overcast vision file (`vision/mp_dome.vision`) and an original overcast sky
(`images/sky_sp_af_chase_ft.dds`, drawn by a script). The script does nothing on other maps. Do not load it with
`cx_snow`, `cx_skybox` or `cx_examples`: they replace the same vision file or sky.

## Source

Source of the rain example: new particle-cloud effects played by a script, a recoloured stock effect and two loose
files (`loose/`). The player README is
[`console/_codxe/games/iw5/mods/cx_rain/README.txt`](../../console/_codxe/games/iw5/mods/cx_rain/README.txt).

```
python build.py --help
```
