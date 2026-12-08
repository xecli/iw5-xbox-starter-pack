# cx_killstreaks

## What it does

The UAV costs 2 kills instead of 3. Nothing else changes.

The mod carries the game's killstreak table, mp/killstreaktable.csv, in its mod.ff under the stock name, so the game
uses it in place of its own. One row is changed: the UAV row's two kill counts, 3 and 3, are now 2 and 2.

## Source

Source of the killstreak table example: the UAV costs 2 kills instead of 3.
The player README is [`console/_codxe/games/iw5/mods/cx_killstreaks/README.txt`](../../console/_codxe/games/iw5/mods/cx_killstreaks/README.txt).

```
python build.py --help
```
