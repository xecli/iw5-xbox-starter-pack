# cx_examples

## What it does

One small mod with five examples, each easy to see or hear. Every value in it was made for this example; nothing is
copied from the game's files. The game's asset names are used only to say which asset is replaced.

- E1, localized strings (mod.ff, english mod.str): the main Multiplayer menu reads "CREATE A CLASS (CX EXAMPLES)".
- E2, vision file (mod.ff, vision/mp_dome.vision): any match on Dome is tinted warm amber.
- E3, sound with its alias and curve (mod.ff, sound mouse_over): moving the cursor in a menu plays a two-note chime.
- E4, effect (mod.ff, fx smoke/smoke_grenade_11sec_mp): a thrown Smoke Grenade makes a green cloud.
- E5, string table (loose file mp/didyouknow.csv): the tip on a match's loading screen starts with "CX EXAMPLES:" (the
  tip texts are strings of E1).

## Source

Source of the cx_examples example mod. The player README, with what it does and how to build it, is
[`console/_codxe/games/iw5/mods/cx_examples/README.txt`](../../console/_codxe/games/iw5/mods/cx_examples/README.txt).

```
python build.py --help
```
