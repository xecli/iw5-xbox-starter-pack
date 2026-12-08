# cx_stockscript

## What it does

The game runs this mod's copy of its Team Deathmatch script, maps/mp/gametypes/war, instead of its own. The copy is
the game's script with one addition: at every spawn in Team Deathmatch a bold line in the middle of the screen reads

```text
Team Deathmatch script replaced by cx_stockscript
```

The rules of the mode do not change. Other modes are not touched.

cx_hello adds a new script next to the game's; this example replaces one of the game's scripts under its own name,
which is how a mod changes how a stock mode plays.

## Source

Source of the stock script example: the game's Team Deathmatch script, replaced under its own name, shows a line at every spawn.
The player README is [`console/_codxe/games/iw5/mods/cx_stockscript/README.txt`](../../console/_codxe/games/iw5/mods/cx_stockscript/README.txt).

```
python build.py --help
```
