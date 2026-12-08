# cx_anim_newname

## What it does

Adds a third-person animation under a new name, pb_cx_sprint_smg_right, and makes the game use it for sprinting with
an SMG. A new name needs three assets in mod.ff:

```text
xanim pb_cx_sprint_smg_right    the animation: the game's pb_sprint_smg
                                with the upper body leaning 30 degrees
                                to the RIGHT and the head turned right
animtrees/multiplayer.atr       the player animation tree, with the new
                                name added after pb_sprint_smg
mp/playeranim.script            the player animation script; its SMG
                                sprint line plays the new name
```

Both rawfiles are the game's files with only those lines changed.

## Source

Source of the new animation name example: a third-person animation under a name the game does not have.
The player README is [`console/_codxe/games/iw5/mods/cx_anim_newname/README.txt`](../../console/_codxe/games/iw5/mods/cx_anim_newname/README.txt).

```
python build.py --help
```
