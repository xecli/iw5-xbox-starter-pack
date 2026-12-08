# cx_physpreset

## What it does

The metal buckets on Village fly far and bounce when you shoot them. Nothing else changes.

The mod carries the game's physics preset bucket_metal in its mod.ff under the stock name, so the game uses it in
place of its own. A physics preset says how a loose object that the game moves with physics behaves: how heavy it is,
how much it bounces and slides, and how hard bullets and explosions push it. Five values are changed:

```text
mass                 6    to 1    (much lighter)
bounce               0.1  to 0.9  (bouncy)
friction             0.5  to 0.1  (slides)
bulletForceScale     0.6  to 30   (bullets push it 50 times as hard)
explosiveForceScale  0.18 to 10
```

## Source

Source of the physics preset example: the metal buckets on Village fly far when shot.
The player README is [`console/_codxe/games/iw5/mods/cx_physpreset/README.txt`](../../console/_codxe/games/iw5/mods/cx_physpreset/README.txt).

```
python build.py --help
```
