cx_heronpack: the S1 Heron as an extra sniper rifle, a weapon pack example
==========================================================================

Part of the CodXe IW5 Starter Pack (Call of Duty: Modern Warfare 3, Xbox 360,
title update 24). Off until you turn it on.

What it does
------------
Weapon packs add new weapons to the game's own Create a Class lists. They
are a test feature of CodXe IW5. This pack adds one weapon, the S1 Heron,
as an extra sniper rifle next to the stock ones. The L118A and every other
stock weapon stay as they are.

The Heron is the rifle of the cx_heron example: the same model in black
polymer and dark gunmetal with small coloured lights, the same scope and
scope picture, the red tracer, the red muzzle flash and the rail-gun shot
sound, and the camos you pick in Create a Class show on it. Here it is a
weapon of its own, iw5_cxheron_mp. Damage, range, handling, reload and
every animation are copied from the L118A, so it plays like the L118A.

Turn it on
----------
The pack is in _codxe\games\iw5\weapons\cx_heronpack\ (weapon packs go in
weapons\, not in mods\). Name it in "weapons_on" in
_codxe\games\iw5\codxe.json, for example:

    {
      "base_mods": ["cxfonts"],
      "active_mod": "",
      "menu_theme": "codxe",
      "weapons_on": ["cx_heronpack"]
    }

With Bot Warfare, keep it in "base_mods" as usual:
"base_mods": ["cxfonts", "bot_warfare"]. A weapon pack does not use one of
the four "base_mods" places. Restart the game after a change to
codxe.json. Turn it off: take "cx_heronpack" out of "weapons_on" (read
"Good to know" first).

What you see
------------
Signed in to Xbox Live, Private Match > Create a Class > a class > Primary
Weapon > Sniper Rifles: after the stock sniper rifles the list has one more
entry, "S1 Heron". Its small picture and its stat bars are the L118A's,
and the L118A is still in the list as before. Its attachments are the
L118A's: ACOG Scope, Suppressor, Thermal, Extended Mags, Heartbeat Sensor
and Variable Zoom.

Pick it, save the class and start a match with that class: the rifle in
your hands is the black Heron with its string of small lights, each shot
draws a thick red line and flashes red at the muzzle, and aiming shows a
round scope picture with a thin black cross and a teal rim. With a camo
picked, the stock, forend, receiver, chassis and magazine take the camo
pattern. The kill feed shows the L118A's picture for it.

Change it and build it again
----------------------------
The source is in source\cx_heronpack of the Starter Pack zip. It uses the
model, textures, scope picture and sound of source\cx_heron, so keep both
folders side by side. It needs the same tools and files as cx_heron, which
source\cx_heron\README.md names. Build it with:

    python build.py --oat <folder with Linker.exe> --dump <unpacked common_mp>
                    --zones <folder with the two .ff> --texconv <texconv.exe>

build.py reads the new mod.ff back and stops unless every check passes.
The result is build\console\weapons\cx_heronpack\: mod.ff, weapons.json
and this README. Copy the folder to _codxe\games\iw5\weapons\cx_heronpack\
on the console and restart the game.

weapons.json tells CodXe IW5 what to add: the weapon's name in mod.ff,
the Create a Class list it joins, its name string, its picture, its
description, the five stat bars (accuracy, damage, range, fire rate,
mobility, 0 to 100) and its attachments. The CodXe IW5 documentation
(iw5.md, "Weapon packs") describes every field.

Good to know
------------
- This example was tested on the console: the S1 Heron in Create a Class,
  with a camo, in a match, and still in the class after the match. Not
  all of its attachments have been tried yet.
- Before you take the pack out of "weapons_on" or delete it, give every
  class that uses the Heron a stock weapon and save it. A class that still
  has the Heron when the pack is gone shows the category's default weapon.
- A pack weapon's name must be iw5_<name>_mp with no other "_", and must
  not be a name the game already has.
- Up to 12 pack weapons can be on at once, and each list has only a few
  free places: 1 for assault rifles, 5 to 7 for the others. The Heron takes
  one of the sniper places. codxe.log lists the weapons that were added and
  says why any other was left out.
- Each pack needs zone memory, and CodXe IW5 keeps 48 MB free for the maps,
  so two large packs may not both load. This one is small (about 1 MB).
- Weapon XP and weapon level work; per-weapon stats are not saved.
- Create a Class checks pack weapons with the stock class script only. A
  mod that replaces maps/mp/gametypes/_class makes a class with the Heron
  spawn with the M4A1 and USP .45.
- It does not need cx_heron and does not change the L118A. Do not turn
  on both at once: they hold the Heron's models, materials and pictures
  under the same names.
- As on the L118A, the ACOG and thermal sights take the place of the
  Heron's own scope.
- Other players hear the stock L118A shot from your Heron; only your own
  shot uses the new sound. With the Suppressor the shot is the stock
  silenced sniper sound.

Licence
-------
The S1 Heron (model, textures, lights, scope picture, sound, effect
colours) was made for this Starter Pack by XeCLI and is original work; it
copies no other game's weapon. All of it, the build script, weapons.json
and this text may be copied, changed and used in your own mods without
asking. The stock game files the build copies and changes (the L118A's
weapon file, its attachment files, one sound alias row, two effect files)
remain the game's and are not included; the build reads them from your
own game files.
