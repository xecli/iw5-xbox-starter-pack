# cx_weaponsounds

## What it does

Replaces the sounds you hear from yourself. The player fire sound of the 45 stock weapons (aliases
weap_<gun>_fire_plr) plays a short falling electronic "zap". The 356 player footstep aliases play a short high "tick":

- steps when you run, walk, sprint and crawl (step_<run, walk, sprint, prone>_plr_<surface>)
- the quiet steps of a slow walk or crouch (qstep_..._plr_<surface>)
- the scrape when a sprint stops (Step_scrape_plr_<surface>)
- landing after a jump or fall (Land_plr, qLand_plr, land_plr, qland_plr)

Both sounds are synthesised tones. Each alias row starts from the game's row (volume, distance, mixer group); the
sound file and the falloff curve are new.

## Source

Source of the weapon and footstep sound example: your own gunfire, footsteps and landings replaced (356 aliases).
The player README is [`console/_codxe/games/iw5/mods/cx_weaponsounds/README.txt`](../../console/_codxe/games/iw5/mods/cx_weaponsounds/README.txt).

```
python build.py --help
```
