"""Writes a mod's zone file from the log of a first link, turning every stock asset into a reference.

When the Linker builds a mod with the stock zones loaded (-l common_mp.ff ...), it copies every stock asset your own
assets use (materials, technique sets, images, models) into mod.ff. That makes the file large and can replace stock
assets by accident. This tool reads the Linker log of that first link and writes a zone file in which every asset
that came from one of the stock zones is a reference (`type,,name`): the game takes it from the loaded zone instead.

  - Your own assets (--own) are written as they are.
  - Assets you want copied on purpose (--keep) are written as they are.
  - Images, technique sets and model surfaces from the stock zones get no line: they are only reached through a
    material or model that is a reference already.
  - Shaders, vertex declarations, loaded sounds and sound curves are never listed (the Linker handles them).
  - Assets from zones that are loaded but not named in --ref-zones are left to the Linker, which copies them.

Usage:
    python mkzone.py <first link log> <out .zone> --own "type,name;type,name" [--keep "type,name;..."]
                     [--ref-zones "common_mp;code_post_gfx_mp"]
    python mkzone.py --self-test

Example (a mod with one weapon model and its material):
    python mkzone.py build/linker0.log zone_source/mod.zone --own "xmodel,my_gun;material,mtl_my_gun"

The log is the file written by `Linker.exe --log-file <file>`. Only the Python standard library is used.
"""
import argparse
import os
import re
import sys
import tempfile

SKIP = {'pixelshader', 'vertexshader', 'vertexdecl', 'loadedsound', 'soundcurve'}
INDIRECT = {'image', 'techniqueset', 'xmodelsurfs'}
LOADED = re.compile(r'Loaded (\S+) "(.*)" \(src: ([^)]+)\)')


def split_list(text):
    return [x.strip() for x in text.split(';') if x.strip()]


def make_zone(log_lines, own, keep=(), ref_zones=('common_mp', 'code_post_gfx_mp'), language='english'):
    """Returns (zone text, references, assets left for the Linker to copy)."""
    own, keep, ref_zones = list(own), list(keep), set(ref_zones)
    refs, copied = [], []
    for line in log_lines:
        m = LOADED.match(line)
        if not m or m.group(3) == 'disk':
            continue
        t, n, z = m.groups()
        entry = f'{t},{n}'
        if t in SKIP or entry in keep or entry in own:
            continue
        if z in ref_zones:
            if t not in INDIRECT and f'{t},,{n}' not in refs:
                refs.append(f'{t},,{n}')
        else:
            copied.append(f'{entry} ({z})')
    out = [f'>game,IW5Xenon', f'>language,{language}', '',
           '// Stock assets used by reference (not copied)'] + refs + ['']
    if keep:
        out += ['// Stock assets copied on purpose'] + keep + ['']
    out += ['// Own assets'] + own
    return '\n'.join(out) + '\n', refs, copied


def self_test():
    log = [
        'Loaded material "mtl_my_gun" (src: disk)',
        'Loaded techniqueset "mc_l_sm_r0c0n0s0" (src: common_mp)',
        'Loaded image "~my_gun_col" (src: disk)',
        'Loaded material "mc/mtl_stock_metal" (src: common_mp)',
        'Loaded image "stock_metal_col" (src: common_mp)',
        'Loaded pixelshader "ps_x" (src: common_mp)',
        'Loaded xmodel "my_gun" (src: disk)',
        'Loaded xmodel "weapon_stock_part" (src: common_mp)',
        'Loaded material "mtl_from_map" (src: mp_dome)',
        'some other line',
    ]
    text, refs, copied = make_zone(log, ['xmodel,my_gun', 'material,mtl_my_gun'], ['xmodel,weapon_stock_part'])
    expect_refs = ['material,,mc/mtl_stock_metal']
    assert refs == expect_refs, refs
    assert copied == ['material,mtl_from_map (mp_dome)'], copied
    assert 'xmodel,weapon_stock_part' in text and 'xmodel,,weapon_stock_part' not in text
    assert text.startswith('>game,IW5Xenon\n>language,english\n')
    assert 'techniqueset' not in text and 'image' not in text and 'pixelshader' not in text
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, 'linker0.log')
        with open(path, 'w', encoding='utf8') as f:
            f.write('\n'.join(log) + '\n')
        out = os.path.join(d, 'mod.zone')
        main([path, out, '--own', 'xmodel,my_gun;material,mtl_my_gun', '--keep', 'xmodel,weapon_stock_part'])
        assert open(out, encoding='utf8').read() == text
    print('mkzone self-test passed')


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('log', nargs='?')
    p.add_argument('out', nargs='?')
    p.add_argument('--own', default='')
    p.add_argument('--keep', default='')
    p.add_argument('--ref-zones', default='common_mp;code_post_gfx_mp')
    p.add_argument('--language', default='english')
    p.add_argument('--self-test', action='store_true')
    a = p.parse_args(argv)
    if a.self_test:
        return self_test()
    if not a.log or not a.out or not a.own:
        p.error('give the log, the output file and --own')
    with open(a.log, encoding='utf8', errors='replace') as f:
        text, refs, copied = make_zone(f, split_list(a.own), split_list(a.keep), split_list(a.ref_zones), a.language)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, 'w', encoding='utf8', newline='\n') as f:
        f.write(text)
    print(f'{len(refs)} references, {len(split_list(a.keep))} kept, {len(split_list(a.own))} own, '
          f'{len(copied)} left for the Linker to copy')
    for c in copied:
        print('  copied by the Linker: ' + c)


if __name__ == '__main__':
    sys.exit(main())
