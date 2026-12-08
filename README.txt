CodXe IW5 Starter Pack v1.0.1
=============================

Optional content for CodXe IW5 v1.0.0 (Call of Duty: Modern Warfare 3,
Xbox 360, title update 24). CodXe IW5 on its own keeps the game's stock look
and brings no content. This pack adds a look, a game mode, a small test map and
30 example mods with their source, plus the source of one more example
(cx_reskin, player models) that you build from your own game files.

In this zip
-----------
_codxe\    goes on the console, into the game folder
source\    stays on your PC: the source of the example mods
tools\     stays on your PC: the modding tools (Python 3)

What you get
------------
On as soon as you install it:

- the CodXe IW5 menu theme: dark green clouds, a teal selection bar and a
  new menu background
- mods\cxfonts    menu and HUD fonts, redrawn, with Xbox button icons
- mods\gtnw       Global Thermonuclear War as a playable game mode
- usermaps\mp_testroom
                  Test Room: one small room for trying mods and bots

Off until you turn them on: the example mods (see "The examples").

Requirements
------------
- CodXe IW5 v1.0.0 installed and working (the separate CodXe IW5 zip).
- Call of Duty: Modern Warfare 3 with title update 24 (TU24).
- An Xbox 360 that runs unsigned code (RGH, JTAG or a development kit).
  The pack was not tried on Xenia Canary.
- For Private Match, System Link and Split Screen. Never play public
  matches with it; signed in, use Private Match only. Read the Xbox Live
  note first: https://github.com/xecli/codxe/tree/iw5#xbox-live

Install
-------
1. Copy the _codxe folder of this zip into the game folder, for example
   Hdd:\Games\Modern Warfare 3\, and let it merge with the _codxe folder
   that is already there.
2. Restart the game.

The pack brings its own _codxe\games\iw5\codxe.json and replaces yours. If
you already load mods, back your file up first and add your lines back.

That is all. The menus have the new look, Global Thermonuclear War is in
Alternate game modes, and Test Room is in the CUSTOM MAPS
row of the Private Match, System Link and Split Screen map lists.

The pack's codxe.json
---------------------
    {
      "base_mods": ["cxfonts"],
      "active_mod": "",
      "menu_theme": "codxe"
    }

- "base_mods" lists up to four mod folders that stay loaded. The fonts are
  one of them.
- "active_mod" is one more mod, read last. It is empty here.
- "menu_theme": "codxe" turns on the menu colours. Take the line out for
  the stock colours.
Global Thermonuclear War and Test Room need no line.

With Bot Warfare SE, add it next to the fonts:
    "base_mods": ["cxfonts", "bot_warfare"]

The examples
------------
The examples are in mods\ but not in codxe.json, so they are not loaded.
To turn one on, add its folder name to "base_mods" and restart the game:

    "base_mods": ["cxfonts", "cx_hello"]

Then start a Private Match: at your first spawn a white line in the middle
of the screen reads "Hello <your name>: cx_hello is running".

Each example has a README.txt in its folder that says what you see or hear,
how to change it and how to build it again.

Scripts
- cx_hello           one new script that greets you at your first spawn
- cx_fx              a new smoke effect, played by a script
- cx_popup           a new menu, opened by a script after your first spawn
- cx_waypoints       Bot Warfare waypoints for the test room
- cx_stockscript     the game's Team Deathmatch script, replaced by a copy
                     that shows a line at every spawn

Game rules and settings
- cx_killstreaks     the killstreak table: the UAV costs 2 kills, not 3
- cx_config          a loose config file: after System Link the minimap
                     is half as large again
- cx_attachment      the suppressor attachment: a gun with a Suppressor
                     fires about four times as fast
- cx_vehicle         the Assault Drone's vehicle file: it drives and turns
                     about four times as fast
- cx_physpreset      a physics preset: the metal buckets on Village fly far
                     when shot

Text, menus and sound
- cx_examples        a menu text, a tint for Dome, a green smoke grenade,
                     loading screen tips and a cursor chime, in one mod
- cx_hudmenu         the in-game HUD with an amber weapon panel
- cx_menusound       the menu cursor plays a chime
- cx_menumusic       new main menu music
- cx_weaponsounds    your own gunfire, footsteps and landings

Effects
- cx_tracer          the assault rifle tracer: thick and magenta, on every
                     shot
- cx_surfacefx       the surface effects table: spark bursts where your
                     empty cases land
- cx_rain            rain on Dome, with splashes at your feet, grey fog,
                     a darker vision file and an overcast sky
- cx_snow            snow on Dome, with thick white fog, a cold vision
                     file and a pale snow sky

Pictures
- cx_icons           27 menu and HUD pictures: emblem, title, prestige
                     icons, scope overlays, hit marker, a plan of Dome
- cx_skybox          a new sky for Dome
- cx_loadscreen      a new loading screen for Dome
- cx_gloves          the gloves as matte tan suede
- camos\cx_camos     a camo set: BASALT, TIDEWATER and EMBER in camo rows
                     1-3, turned on with "camo_set": "cx_camos"

Weapons, models and animations
- cx_heron           the S1 Heron sniper rifle, with its own model, in the
                     place of the L118A
- weapons\cx_heronpack
                     the S1 Heron as a weapon pack: an extra sniper rifle
                     in Create a Class next to the L118A, turned on with
                     "weapons_on": ["cx_heronpack"]. Weapon packs are a
                     CodXe IW5 test feature
- cx_wpnicon         a new weapon with its own HUD and kill icon
- cx_anim_viewmodel  a first-person animation (ACR 6.8 idle)
- cx_anim_sprint     third-person sprint animations (players lean left)
- cx_anim_newname    an animation under a new name (SMG sprint leans right)
- source\cx_reskin   new armour and gloves for both teams. Source only: you
                     build it from your own game files, see its README.md

When two mods replace the same thing, the one listed later wins:
cx_examples and cx_menusound both replace the cursor sound, cx_anim_sprint
and cx_anim_newname both change the SMG sprint. cx_rain and cx_snow replace
the same vision file and sky of Dome: load only one of them, and neither
with cx_skybox (the same sky) or cx_examples (the same vision file).

Make your own mod
-----------------
"Your first mod" takes about 15 minutes: you change the text of cx_hello,
build it on your PC and see it in the game.
https://github.com/xecli/iw5-xbox-starter-pack/blob/main/docs/first-mod.md

You need Python 3, gsc-tool 1.4.10 by xensik and OpenAssetTools IW5 Xbox 360
(the oat-xenon zip). tools\README.md lists the tools; six of them have
a --self-test option that checks they run on your PC.

    tools\build_script.py   one .gsc to a .gscbin (compile, vector fix)
    tools\convert_iwd.py    a Plutonium IW5 .iwd to a mod folder
    tools\zone              link a mod with stock assets as references
    tools\images            PNG to DDS with every level; camo masks
    tools\sound             WAV check, alias list, curve, .xma check
    tools\anim              Mixamo or BVH animations to player animations
    tools\weapon            a weapon mesh onto a stock weapon's bones
    tools\rig               a character onto the stock player skeleton
    tools\map               a new custom map copied from Test Room

The examples were made for this pack and may be copied, changed and used in
your own mods. Some carry the game's own files with a change (the GTNW
script, HUD menus, animations, sound alias files, a weapon file): their
README.txt says which, and THIRD-PARTY.md lists them all.

To remove a part
----------------
- Theme: take "menu_theme" out of codxe.json.
- Background: delete images\background_image.dds and
  images\background_image_blur_less.dds.
- Promo picture: delete images\iotd_image.dds.
- Fonts: take cxfonts out of "base_mods" and delete mods\cxfonts.
- Global Thermonuclear War or Test Room: delete mods\gtnw or
  usermaps\mp_testroom.
- An example: take it out of "base_mods"; you may also delete its folder.
Restart the game after a change.

Known limits
------------
- Global Thermonuclear War needs a map with a nuke site. Of the stock maps
  only Terminal has a usable one; other stock maps are refused in the lobby.
  mods\gtnw\mapsites.txt lists the stock maps and can be edited.
- A match holds at most 4704 materials. The menu fonts add 10, and the
  largest stock maps (Resistance, Decommission, Piazza and Fallen) leave
  room for only about 20 materials from mods. CodXe IW5 refuses a lobby
  start that would go over the limit; a map rotation or a map vote can
  still hit the game's error.
- CodXe IW5 lists at most 16 custom maps; the test room counts.
- "base_mods" takes at most four mods; the fonts use one.
- Test Room is offered in Free-for-all, Team Deathmatch
  and Kill Confirmed. The teams are SAS and Inner Circle.
- Gold and other shiny camos look flat in the test room (on stock maps
  they shine as usual).
- The fonts are not as wide as the stock ones in every letter, so text in
  some menus takes a little more or less room.
- CodXe IW5 loads at most 256 loose pictures per launch, all mods and
  folders together. The pack's menu pictures use 3, cx_skybox 1,
  cx_rain 1, cx_snow 1, cx_loadscreen 1, cx_gloves 6, the camo set 9 and
  cx_icons 27.
- New sounds need xma2encode from the Xbox 360 SDK. It is not in this zip
  and is not a public download. The sound examples come with their sounds
  already encoded.
- Not in the pack: languages other than English.

Get help
--------
- Discord: ask in #help on the XeCLI Discord:
  https://discord.gg/ANHJMytHd7
- GitHub Issues:
  https://github.com/xecli/iw5-xbox-starter-pack/issues
- First checks:
  https://github.com/xecli/codxe/blob/iw5/docs/troubleshooting.md

Attach to a report: codxe.log and codxe.prev.log from _codxe\games\iw5\,
your codxe.json, the map and mode, and what you did.

Fixes
-----
- Global Thermonuclear War, nuke site on the minimap (v1.0.0): the site
  showed a checkered "missing" square. The mode script asked for
  compass_waypoint_* icons, which MW3 does not have. The site now uses the
  M.O.A.B. killstreak icon (dpad_killstreak_nuke).

Related projects
----------------
- CodXe IW5: the plugin. Install it first.
  https://github.com/xecli/codxe (branch iw5)
- Starter Pack (this zip): https://github.com/xecli/iw5-xbox-starter-pack
- Bot Warfare SE 2.4.1-XenonSE: bots, with a host menu made for a TV and a
  controller. https://github.com/xecli/iw5-bot-warfare-xenon/tree/xenonse
- IW5 Xbox Script Collection: game modes and gameplay scripts, ported from
  Resxt's Plutonium scripts.
  https://github.com/xecli/IW5-Xbox-Script-Collection/tree/xbox-ports
- OpenAssetTools IW5 Xbox 360: the PC tools that build fastfiles and
  assets. https://github.com/xecli/OpenAssetTools/tree/iw5-xenon
  Guide: https://xecli.github.io/OpenAssetTools/

Support
-------
If you'd like to support development, you can do so on Patreon:
https://www.patreon.com/c/XeCLI

Credits
-------
- Global Thermonuclear War: the game's own gtnw script (Infinity Ward),
  decompiled with gsc-tool and set up as a CodXe IW5 mode by XeCLI.
- Menu fonts (cxfonts), menu theme and background by XeCLI.
  Questrial by Joe Prince, Admix Designs, SIL Open Font License 1.1.
- Test Room by XeCLI, with its own loading screen and preview picture.
- The example mods by XeCLI, built with OpenAssetTools IW5 Xbox 360, our
  fork of OpenAssetTools by Laupetin and its contributors; the scripts
  compiled with gsc-tool by xensik.
- Sky photo of cx_skybox: "Kloofendal 48d Partly Cloudy (Pure Sky)" by Greg
  Zaal and Jarod Guest, Poly Haven (CC0).
- Textures: Poly Haven (CC0): Concrete Tile Facade and Raw Plank Wall
  (polyhaven.com).
- Licences: LICENSE (our work), OFL.txt (Questrial), THIRD-PARTY.md (all
  third-party material and the game files with a change).
- Call of Duty: Modern Warfare 3 is a game by Infinity Ward and Activision.
  This project is not affiliated with them.
