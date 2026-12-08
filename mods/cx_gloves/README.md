# cx_gloves

## What it does

Turns three gloves of the first-person hands into matte coyote tan suede: a picture drawn for this example replaces
their colour maps, and an even, low specular map replaces their specular maps so they do not shine. The model and
material stay the game's; only the pictures change.

```text
images\viewmodel_delta_glove_col.dds              Delta Force gloves, colour
images\viewmodel_rissian_glove_col.dds            Spetsnaz gloves (the game's spelling), colour
images\viewmodel_ghillie_desert_glove_col.dds     desert ghillie (sniper) gloves, colour
images\~viewmodel_delta_glove_spc-rg~bc20b282.dds Delta Force gloves, specular
images\~viewmodel_rissian_glove_spc-~6a69ac74.dds Spetsnaz gloves, specular
images\~viewmodel_ghillie_glove_spc-~fba37a81.dds ghillie gloves, specular
```

The colour maps are 1024 x 1024 DXT1 and the specular maps 1024 x 1024 DXT5, all with 11 levels, like the game's. A
specular map's colour is how strong the highlight is and its alpha how sharp; here both are low. The names of the
specular maps, with "~" and a hash, are the game's own image names (the glove material names them). The game streams
the levels of big pictures separately, so a replacement must have every level, or the stock picture shows at some
distances.

## Source

A loose glove reskin: three stock glove colour maps and their specular maps replaced by an original matte tan suede, at every level. `make_gloves.py` draws the pictures.
The player README is [`console/_codxe/games/iw5/mods/cx_gloves/README.txt`](../../console/_codxe/games/iw5/mods/cx_gloves/README.txt).

```
python make_gloves.py
```
