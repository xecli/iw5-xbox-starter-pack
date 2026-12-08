# cx_vehicle

## What it does

The Assault Drone killstreak drives and turns about four times as fast. Nothing else changes: its gun, its health and
the time it lasts stay as they are.

The mod carries the game's vehicle file of the Assault Drone, remote_ugv_mp, in its mod.ff under the stock name, so
the game uses it in place of its own. Five values are four times the game's: topSpeed (10 to 40), accel (15 to 60),
rotRate (120 to 480), rotAccel (360 to 1440) and reverseSpeed (10 to 40).

## Source

Source of the vehicle example: the Assault Drone drives and turns about four times as fast.
The player README is [`console/_codxe/games/iw5/mods/cx_vehicle/README.txt`](../../console/_codxe/games/iw5/mods/cx_vehicle/README.txt).

```
python build.py --help
```
