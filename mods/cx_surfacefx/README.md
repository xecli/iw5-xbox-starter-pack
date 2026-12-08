# cx_surfacefx

## What it does

Small spark bursts flash where your empty cases land. Nothing else changes.

When an empty case from a gun comes to rest, the game plays a small effect on the surface it lands on. Which effect,
for which case and which surface, comes from the game's surface effects table, an asset with an empty name. The mod
carries that table in its mod.ff under the same empty name, so the game uses it in place of its own. Every effect in
it is the game's own spark burst, misc/spark_death: six kinds of case (20mm, ammo case, pistol, rifle, belt link,
shotgun shell) on 31 kinds of surface.

## Source

Source of the surface effects example: spark bursts where empty cases land.
The player README is [`console/_codxe/games/iw5/mods/cx_surfacefx/README.txt`](../../console/_codxe/games/iw5/mods/cx_surfacefx/README.txt).

```
python build.py --help
```
