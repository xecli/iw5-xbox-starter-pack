# cx_config

## What it does

After you choose System Link, the minimap in the top-left corner of the screen is half as large again.

The game runs the config file default_systemlink.cfg each time you choose System Link in the main Multiplayer menu and
each time you pick a game mode there. This mod carries that file, loose in its folder, with one line added after the
game's line "reset cg_fovscale":

```text
set compassSize 1.5
```

compassSize scales the minimap: 1 is the game's own size, 1.5 is half as large again, 2 is twice the size. Every other
line is the game's.

## Source

Source of the loose config file example: after you choose System Link, the minimap is half as large again (`compassSize 1.5`).
The player README is [`console/_codxe/games/iw5/mods/cx_config/README.txt`](../../console/_codxe/games/iw5/mods/cx_config/README.txt).

There is nothing to build: `loose/default_systemlink.cfg` goes into the mod folder as it is.
