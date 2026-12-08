# Your first mod

In about 15 minutes you turn on `cx_hello`, a small script mod from the Starter Pack, see it run on the console,
change its text, build it again on your PC and see your own text in the game. At the end you copy it into a mod of
your own.

## You need

- An Xbox 360 with [CodXe IW5](https://github.com/xecli/codxe/tree/iw5) and the Starter Pack installed
  ([Install](../README.md#install)).
- A way to copy files to the console: FTP or a USB drive.
- On your PC:
  - [Python 3](https://www.python.org/downloads/);
  - [gsc-tool 1.4.10](https://github.com/xensik/gsc-tool/releases) by xensik, the script compiler;
  - OpenAssetTools IW5 Xbox 360: `oat-xenon-v1.0.0.zip` from its
    [releases page](https://github.com/xecli/OpenAssetTools/releases), extracted to a folder of its own.

The paths below are those of the Starter Pack zip, where the sources are in `source\`. In this repository the same
folders are under `mods/`.

## 1. Turn on cx_hello

`cx_hello` is on the console in `_codxe\games\iw5\mods\cx_hello\`, but nothing loads it yet. Open
`_codxe\games\iw5\codxe.json` and add `"cx_hello"` to `base_mods`:

```json
{
  "base_mods": ["cxfonts", "cx_hello"],
  "active_mod": "",
  "menu_theme": "codxe"
}
```

`codxe.json` is read once, when the game starts. Start MW3 again, then start a Private Match or a System Link game on
any map.

## 2. See it run

At your first spawn a white line appears in the middle of the screen:

```text
Hello <your name>: cx_hello is running
```

and one line in the message feed at the lower left:

```text
cx_hello: a script mod from mod.ff, built with OpenAssetTools
```

> [!TIP]
> Nothing on screen? Copy `_codxe\games\iw5\codxe.log` to your PC and search it for `cx_hello`. A line ending in
> `loaded: main yes, init yes` means the script ran. If the mod is not mentioned at all, check `codxe.json`: a missing
> comma or quote stops every mod from loading, and the log says where.

## 3. Change the text

On your PC, open `source\cx_hello\scripts\cx_hello.gsc` in a text editor and find this line:

```c
self iprintlnbold( "Hello " + self.name + ": cx_hello is running" );
```

Change it, for example to:

```c
self iprintlnbold( "My first mod works, " + self.name );
```

Save the file.

## 4. Build it

A script cannot go to the console as text. It is compiled, and then packed into a fastfile called `mod.ff`.
`build.py` does both. Open a terminal in `source\cx_hello` and give it the paths of gsc-tool and your OpenAssetTools
folder:

```bat
cd source\cx_hello
python build.py --gsc-tool C:\tools\gsc-tool\gsc-tool.exe --oat C:\tools\oat-xenon
```

It runs four steps:

1. gsc-tool compiles every `scripts\*.gsc` for the Xbox 360;
2. `fix_vectors.py` repairs the vector constants gsc-tool writes (see the note below) and checks the result;
3. the OpenAssetTools Linker packs the compiled scripts into `build\mod.ff`;
4. the Unlinker lists the new `mod.ff`, and the build stops if a script is missing from it.

The last line it prints names the scripts in the new file: `scripts: scripts/cx_hello`. If the build stops, the reason
is in `build\gsc-tool.log`, `build\fix_vectors.log` or `build\linker.log`.

> [!WARNING]
> Never skip the vector fix. gsc-tool 1.4.10 writes vector constants such as `( 0, 0, 50 )` in a way that can freeze
> the console. `build.py` and `tools\build_script.py` always run the fix. If you compile by hand, run
> `source\cx_hello\fix_vectors.py` on every compiled script before you link, then once more with `--check`:
>
> ```bat
> python fix_vectors.py C:\tools\gsc-tool\gsc-tool.exe my_script.gscbin
> python fix_vectors.py --check C:\tools\gsc-tool\gsc-tool.exe my_script.gscbin
> ```

## 5. Copy it and play

Copy `source\cx_hello\build\mod.ff` over `_codxe\games\iw5\mods\cx_hello\mod.ff` on the console. Quit MW3, start it
again and start a match. The middle line now shows your text.

## 6. Make it your own mod

1. Copy `source\cx_hello` to a new folder, for example `source\my_mod`, and delete its `build` folder.
2. Rename `scripts\cx_hello.gsc` to `scripts\my_mod.gsc`. Inside it, rename the dvar `cx_hello_message` and the
   `pers` key `cx_hello_seen`, so the two mods cannot clash.
3. Run `build.py` as in step 4.
4. Make the folder `_codxe\games\iw5\mods\my_mod\` on the console and copy `build\mod.ff` into it.
5. Add `"my_mod"` to `base_mods` and restart the game.

Every script under `scripts\` becomes a script of the mod. At each map start CodXe IW5 calls its `main()` and then
its `init()`, as Plutonium does; both are optional. Scripts run on the console that hosts.

## What to try next

- `cx_examples` shows five other things a mod can replace: a menu text, a vision file, a sound, an effect and a
  string table. Turn it on the same way, read its `README.txt`, then change the values at the top of
  `source\cx_examples\make_sources.py` and run `build.py`.
- Pictures need no build at all: `cx_skybox`, `cx_loadscreen` and `cx_icons` are folders of DDS files: replace a
  file with your own picture of the same size and format (`tools\images\make_dds.py` writes them).
- To give a weapon from a script, use `setspawnweapon` and then `switchtoweaponimmediate`, as shown in
  [the reference](https://github.com/xecli/codxe/blob/iw5/docs/iw5.md#giving-a-new-weapon). With `switchtoweapon`
  alone the gun can stay invisible until the first weapon change.
- The other examples each cover one kind of mod: [the list](../README.md#the-examples).
- Porting a Plutonium script: `tools\build_script.py` builds one `.gsc`, `tools\convert_iwd.py` converts an
  `.iwd`, and [Coming from Plutonium](https://github.com/xecli/codxe/blob/iw5/docs/from-plutonium.md) lists what is
  different.

## Limits to keep in mind

- All loaded mods together can hold 64 new scripts and 384 KB of script memory.
- `base_mods` takes four mods. Where two mods replace the same thing, the one listed later wins, and the active mod
  wins over all of them.
- A script that calls a function the game does not have stops the map start with the game's error. The last
  `loading script` line of `codxe.log` names the script.

If you are stuck, ask in `#help` on the [XeCLI Discord](https://discord.gg/7fyndzCjkk).
