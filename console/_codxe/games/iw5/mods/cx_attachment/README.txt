cx_attachment: a stock attachment example for CodXe IW5
=======================================================

Part of the CodXe IW5 Starter Pack (Call of Duty: Modern Warfare 3, Xbox 360,
title update 24). Off until you turn it on.

What it does
------------
A gun with a Suppressor fires about four times as fast. Nothing else
changes.

The mod carries the game's suppressor attachment, silencer, in its mod.ff
under the stock name, so the game uses it in place of its own. One value is
changed: fireTimersScale, which scales the time between two shots, is 0.25
instead of 1.0. The suppressor still makes the gun quiet and still lowers its
damage as usual.

Turn it on
----------
Add "cx_attachment" to "base_mods" in _codxe\games\iw5\codxe.json, for
example:

    {
      "base_mods": ["cxfonts", "cx_attachment"],
      "active_mod": "",
      "menu_theme": "codxe"
    }

With Bot Warfare: "base_mods": ["cxfonts", "bot_warfare", "cx_attachment"].
"base_mods" takes at most four mod folders. Restart the game after a change
to codxe.json. Turn it off: take "cx_attachment" out of codxe.json again.

Do not load it together with another mod that replaces the silencer
attachment: the mod listed later in codxe.json wins.

What you see
------------
In a match (Private Match, System Link or Split Screen), with a class that
has an assault rifle (M4A1, ACR 6.8, SCAR-L, AK-47 ...) and the Suppressor
attachment: hold the trigger. The gun fires about four times as fast as the
same rifle without the Suppressor, and a magazine is empty in a moment. The
same rifle without the Suppressor fires at its usual rate.

Change it and build it again
----------------------------
The source is in the folder source\cx_attachment of the Starter Pack zip:

    zone.txt                         one line: attachment,silencer
    assets\attachment\silencer.json  the game's attachment, one value changed
    build.py                         links mod.ff and checks it

silencer.json is an OpenAssetTools attachment file: the scales an attachment
puts on the gun (damage, fire timers, spread, kick ...), the models it shows
and what it adds (silenced). Change a value, then, in source\cx_attachment:

    python build.py --oat <folder with Linker.exe> --zones <folder with the two .ff>

You need Python 3, OpenAssetTools IW5 Xbox 360 (the oat-xenon zip from its
Releases page) and two zone files copied from your own console's game folder:
common_mp.ff and code_post_gfx_mp.ff (the Linker loads them, so the
suppressor models the attachment names become references instead of
copies). build.py unpacks the new mod.ff again and stops unless the
attachment reads back as written and fireTimersScale is the value in
build.py (change it there too). The result is
build\console\mods\cx_attachment\mod.ff: copy it to
_codxe\games\iw5\mods\cx_attachment\ on the console and restart the game.

Good to know
------------
- Assault rifles, submachine guns and light machine guns share this
  suppressor. Pistols and machine pistols use silencer02, sniper rifles and
  shotguns silencer03; they are not changed. To change those, unlink
  common_mp.ff with the OpenAssetTools Unlinker, take their .json from the
  attachment folder and add their own zone.txt lines.
- An attachment replaces the stock one from mod.ff, under its stock name, as
  here. Every gun that can take it is changed at once.

Licence
-------
attachment/silencer.json is an asset of Call of Duty: Modern Warfare 3
(Infinity Ward, Activision), unpacked with OpenAssetTools, with one value
changed; it is here only so the example can be built and is of no use
without the game. The build script and this text were written for this
Starter Pack by XeCLI and may be copied, changed and used in your own mods
without asking.
