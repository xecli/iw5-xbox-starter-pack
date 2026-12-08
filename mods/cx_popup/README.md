# cx_popup

## What it does

Adds a new menu, cx_popup, and opens it from a script. The menu is a copy of the layout of the game's End Game popup
under the new name, titled "Hello from a script menu", with two buttons, CLOSE (A) and CLOSE (B), that only close it.
A menu is found by name only when a menu list loads it, so the game's list ui_mp/scriptmenus/popup_leavegame.menu
comes along with one loadMenu line added. The script scripts/cx_popup.gsc opens the menu once, 3 seconds after your
first spawn.

## Source

Source of the new menu example: a menu of its own, opened by a script.
The player README is [`console/_codxe/games/iw5/mods/cx_popup/README.txt`](../../console/_codxe/games/iw5/mods/cx_popup/README.txt).

```
python build.py --help
```
