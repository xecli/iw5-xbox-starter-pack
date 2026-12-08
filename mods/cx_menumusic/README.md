# cx_menumusic

## What it does

Replaces the main menu music (alias music_mainmenu_mp) by a soft looping 4-note rising arpeggio that repeats every 4.8
seconds, a synthesised tone. The game streams its menu music from the disc; OpenAssetTools writes no streamed sounds,
so the alias here plays a loaded sound from mod.ff instead, looping.

## Source

Source of the menu music example: the main menu music replaced.
The player README is [`console/_codxe/games/iw5/mods/cx_menumusic/README.txt`](../../console/_codxe/games/iw5/mods/cx_menumusic/README.txt).

```
python build.py --help
```
