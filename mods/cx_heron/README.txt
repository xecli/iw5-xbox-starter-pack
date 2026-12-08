cx_heron: the S1 Heron, a new sniper rifle in the place of the L118A
====================================================================

Part of the CodXe IW5 Starter Pack (Call of Duty: Modern Warfare 3, Xbox 360,
title update 24). Off until you turn it on.

What it does
------------
The stock L118A (the game files call it L96A1) becomes the S1 Heron, a rifle
made for this pack: its own model in black polymer and dark gunmetal with
small coloured lights along the barrel and stock, its own scope,
a red tracer, a red muzzle flash, a rail-gun shot sound and its own scope
picture. Create a Class lists it as "S1 Heron", and the camos you pick in
Create a Class show on it as on the stock rifle. Damage, range, handling,
reload and every animation are the L118A's, so game balance does not change.
No other weapon changes.

Turn it on
----------
It is already in _codxe\games\iw5\mods\; add "cx_heron" to "base_mods" in
_codxe\games\iw5\codxe.json, for example:

    {
      "base_mods": ["cxfonts", "cx_heron"],
      "active_mod": "",
      "menu_theme": "codxe"
    }

"base_mods" takes at most four mod folders. Restart the game after a change
to codxe.json. Turn it off: take "cx_heron" out of codxe.json again.

What you see and hear
---------------------
Create a Class, Primary, Sniper Rifles: the entry that was "L118A" reads
"S1 Heron" (its small picture is still the L118A's). In a match the rifle in
your hands is black polymer (stock and forend) and dark gunmetal
(receiver), with a parkerised barrel, a bright steel bolt, slightly worn
edges, "S1 HERON" engraved on the forend and a string of small lights.
With a camo picked, the stock, forend, receiver, chassis and magazine
take the camo pattern; barrel, bolt, scope and lights keep their own
colours. Gold makes the whole rifle body gold. Each shot
draws a thick red line to the target, flashes red at the muzzle and sounds
like a short electric whine and a crack. Aiming shows a round scope picture
with a thin black cross and a teal rim. Other players and bots carrying the
L118A carry the Heron too.

Known limits
------------
- The scope stays black with every camo (as the stock scope does).
- The picture in the menus and on the kill feed is still the L118A's.
- With the ACOG or the thermal scope the Heron's own scope is replaced by
  that sight, as on the L118A. Their sight pictures are the stock ones.
- With the silencer the shot is the stock silenced sniper sound.
- Other players' shots (heard from outside) keep the L118A's sound.
- The scope picture changes only for this rifle; other sniper rifles keep
  the stock picture.

Change it and build it again
----------------------------
See README.md next to build.py: it names every source file, the tools and
the steps.

Licence
-------
The S1 Heron (model, textures, lights, scope picture, sound, effects
colours) was made for this Starter Pack by XeCLI and is original work; it
copies no other game's weapon. All of it, the build script and this text
may be copied, changed and used in your own mods without asking. The stock
game files it names (animations, stats, attachments) are not included
beyond the small text files the build has to rewrite.
