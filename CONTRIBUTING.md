# Contributing

## What may go in this repository

Only content that may be shared: our own scripts, text and pictures, and third-party material whose licence allows
it (listed in [THIRD-PARTY.md](THIRD-PARTY.md)). The maintainers' release script stops the build if a file name
matches its exclusion list (Mixamo, FBX and BVH files, `xma2encode`, staging folders).

Never add:

- game content: dumped stock assets, stock `.menu` text, stock sound alias files, stock images, sounds encoded from
  game audio. The one exception is a game file an example changes and needs in order to build (a HUD menu, an
  animation, an alias file, a weapon file, a table or another stock asset, the GTNW script); each one is listed in
  THIRD-PARTY.md under "Game files with a change", and its example's `README.txt` says what was changed;
- ports from other games, and characters owned by someone else (fan models);
- anything from the Xbox 360 SDK, including `xma2encode`;
- trial mods and maps, staging folders and console logs. Test Room is the only map.

## Layout

- `console/_codxe/`: the console tree, copied over the console's `_codxe` folder: `codxe.json`, the menu pictures,
  the mods with their built `mod.ff`, the camo set and the test room.
- `mods/<example>/`: the source of each example: `zone.txt`, `assets/`, `scripts/` and `build.py` for the `mod.ff`
  examples, the drawing script for the loose-file ones. It goes into the zip as `source/<example>/`.
- `tools/`: the modding tools ([tools/README.md](tools/README.md)), which go into the zip, and the repository's own
  `build_all.py`.
- `README.txt`: the README at the top of the zip. `docs/`: pages for the repository.

## An example mod

Each example has a `README.txt` for players in `console/_codxe/games/iw5/mods/<mod>/` with the same sections: what
it does, turn it on, what you see, change it and build, licence. A bug fix gets an entry under "Fixes" with the
symptom, the cause and the fix. Each `mod.ff` example has a `build.py` that takes tool paths as arguments and uses
only the Python standard library, except where its README names more. `mods/<example>/README.md` is a short pointer
for the repository. The source-only `cx_reskin` has no console folder: its `README.md` is its player README.

The built `mod.ff` files are committed under `console/`, so the zip can be made without the tools. After a source
change, rebuild with `tools/build_all.py` and copy the new file there.

## The release zip

The maintainers make the release zip from a commit of this repository with their own release script. It takes
`README.txt`, the licences, `console/_codxe/`, the source of every example that has a console folder, the source of
`cx_reskin` (source only, no console folder) and the tools. Build output and `mods/<example>/README.md` stay out,
except the `README.md` of `cx_reskin` and `cx_heron`, which hold their build steps. A pull request needs only the
console tree and the source.
