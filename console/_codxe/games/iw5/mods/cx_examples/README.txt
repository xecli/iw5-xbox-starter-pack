cx_examples: asset replacement examples for CodXe IW5
====================================================

Part of the CodXe IW5 Starter Pack (Call of Duty: Modern Warfare 3,
Xbox 360, title update 24). Off until you turn it on.

One small mod with five examples, each easy to see or hear. Every value in
it was made for this example; nothing is copied from the game's files. The
game's asset names are used only to say which asset is replaced.

- E1, localized strings (mod.ff, english mod.str): the main Multiplayer menu
  reads "CREATE A CLASS (CX EXAMPLES)".
- E2, vision file (mod.ff, vision/mp_dome.vision): any match on Dome is
  tinted warm amber.
- E3, sound with its alias and curve (mod.ff, sound mouse_over): moving the
  cursor in a menu plays a two-note chime.
- E4, effect (mod.ff, fx smoke/smoke_grenade_11sec_mp): a thrown Smoke
  Grenade makes a green cloud.
- E5, string table (loose file mp/didyouknow.csv): the tip on a match's
  loading screen starts with "CX EXAMPLES:" (the tip texts are strings of E1).

Turn it on
----------
Add "cx_examples" to "base_mods" in _codxe\games\iw5\codxe.json, for example:

    {
      "base_mods": ["cxfonts", "cx_examples"],
      "active_mod": "",
      "menu_theme": "codxe"
    }

With Bot Warfare: "base_mods": ["cxfonts", "bot_warfare", "cx_examples"].
"base_mods" takes at most four mod folders. Restart the game after a change
to codxe.json.

Turn it off: take "cx_examples" out of codxe.json again (the folder may stay).
Do not load it together with another mod that replaces the same assets (the
Dome vision file, the mouse_over sound, the smoke grenade effect, the tips
table): the mod listed later in codxe.json wins.

Known limits
------------
- E4: the green cloud is drawn by the game but does not block the sight of
  bots the way the stock smoke does.
- E4 needs a class with a Smoke Grenade as its tactical item.
- E3: every menu that uses the cursor sound plays the chime.

Change it and build it again
----------------------------
The source is in the folder source\cx_examples of the Starter Pack zip:

    make_sources.py   writes every source file from the values in it (texts,
                      vision values, the chime, the effect, the tips table)
    assets\           the files make_sources.py wrote, at their asset paths:
                        english\localizedstrings\mod.str  (E1)
                        vision\mp_dome.vision            (E2)
                        sound\cx_examples\chime.wav and chime.xma, soundaliases\mouse_over.csv,
                        soundaliases\cx_examples_curve.vfcurve  (E3)
                        fx\smoke\smoke_grenade_11sec_mp.json    (E4)
    loose\mp\didyouknow.csv   (E5) goes next to mod.ff, not into it
    build.py          links mod.ff with OpenAssetTools and checks it

You need:
- Python 3 (python.org)
- OpenAssetTools IW5 Xbox 360 (the oat-xenon zip from its Releases page)
- only for a new sound: xma2encode from the Xbox 360 SDK. It is not included
  and not a public download. Without it the build uses chime.xma as it is.

Then, in source\cx_examples:

    python make_sources.py
    python build.py --oat <folder with Linker.exe> [--xma2encode <path of xma2encode.exe>]

build.py unpacks the new mod.ff again and stops unless every asset reads back
as written. The result is build\console\mods\cx_examples\: copy it to
_codxe\games\iw5\mods\cx_examples\ on the console and restart the game.

Notes for your own mods:
- Localized strings go into mod.ff, in a file named mod.str. A loose .str
  file is not read.
- A string table or a rawfile with a folder in its name (vision\...) may also
  be a loose file in the mod folder; the vision file here is in mod.ff to
  show that route.
- Sounds on the Xbox 360 are XMA: a .wav is encoded with xma2encode
  (/BlockSize 2). The alias row names the sound file and the falloff curve.
- The effect is an OpenAssetTools effect file (.json). It names the game's
  smoke sprite sheet (material gfx_smk_white_atlas), which every match has
  loaded; the zone lists it as a reference ("material,,gfx_smk_white_atlas"),
  so it is not copied into mod.ff.

Licence
-------
cx_examples was made for this Starter Pack by XeCLI: the texts, the vision
values, the chime (synthesised by make_sources.py), the effect values and
the tips table. All of it, the build scripts and this text may be copied,
changed and used in your own mods without asking.
