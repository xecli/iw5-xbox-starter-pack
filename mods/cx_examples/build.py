"""Builds the cx_examples mod for CodXe IW5 (Modern Warfare 3, Xbox 360, title update 24).

    python build.py --oat <OpenAssetTools folder> [--xma2encode <xma2encode.exe>] [--out <folder>]

  --oat         the folder of OpenAssetTools for IW5 Xbox (the one with Linker.exe and Unlinker.exe)
  --xma2encode  the XMA encoder of the Xbox 360 SDK (not included, not a public download). Only needed after a
                change to assets/sound/cx_examples/chime.wav: without it the chime.xma next to the .wav is used.
  --out         where the build goes (default: a folder "build" next to this file)

Run make_sources.py first after changing a value in it. Steps:
  1. assets/ is copied to <out>/assets (and chime.wav encoded to chime.xma if --xma2encode is given);
  2. the zone file <out>/zone_source/mod.zone is written (ZONE below);
  3. the OpenAssetTools Linker links it into mod.ff (game IW5Xenon);
  4. the Unlinker lists and unpacks the new mod.ff, and the build stops unless every asset reads back as given;
  5. <out>/console/mods/cx_examples/ gets mod.ff and the loose files of loose/ (mp/didyouknow.csv).
Copy that folder to Hdd:\\Games\\Modern Warfare 3\\_codxe\\games\\iw5\\mods\\cx_examples\\.
Only the Python standard library is used.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = 'cx_examples'
STRING_KEYS = ['MENU_CREATE_A_CLASS_CAPS', 'MPUI_CREATE_A_CLASS_CAP'] + [f'CX_EXAMPLES_TIP_{i}' for i in range(1, 5)]
ZONE = (['// E1 strings (mod.str)'] + [f'localize,{k}' for k in STRING_KEYS] +
        ['// E2 vision of Dome', 'rawfile,vision/mp_dome.vision',
         '// E3 sound: the menu cursor alias, its new sound and falloff curve', 'soundcurve,cx_examples_curve',
         'loadedsound,cx_examples/chime', 'sound,mouse_over',
         '// E4 effect: the smoke grenade cloud. The sprite sheet it draws is the game\'s, used by name (not copied)',
         'material,,gfx_smk_white_atlas', 'fx,smoke/smoke_grenade_11sec_mp'])


def run(args, cwd=None):
    r = subprocess.run(args, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace')
    return r.returncode, r.stdout


def read_str(path):
    out, key = {}, None
    for line in open(path, encoding='utf-8', errors='replace'):
        m = re.match(r'REFERENCE\s+(\S+)', line)
        if m:
            key = m.group(1)
        m = re.match(r'LANG_ENGLISH\s+"(.*)"\s*$', line)
        if m and key:
            out[key] = m.group(1)
    return out


def same_json(x, y):
    """Equal, numbers within the precision of a 32-bit float."""
    if isinstance(x, (int, float)) and isinstance(y, (int, float)):
        return abs(x - y) <= 1e-6 * max(1.0, abs(x), abs(y))
    if isinstance(x, dict) and isinstance(y, dict):
        return x.keys() == y.keys() and all(same_json(x[k], y[k]) for k in x)
    if isinstance(x, list) and isinstance(y, list):
        return len(x) == len(y) and all(same_json(u, v) for u, v in zip(x, y))
    return x == y


def verify(src, unpacked, listing):
    """Every asset of the zone, read back from the new mod.ff, against the file it was made from."""
    fails, lines = [], []
    want, got = read_str(os.path.join(src, 'english/localizedstrings/mod.str')), {}
    d = os.path.join(unpacked, 'english/localizedstrings')
    for f in os.listdir(d) if os.path.isdir(d) else []:
        got.update(read_str(os.path.join(d, f)))
    for k in STRING_KEYS:
        if got.get(k) != want.get(k):
            fails.append(f'string {k}: {got.get(k)!r}')
    lines.append(f'E1 strings: {len(STRING_KEYS)} keys checked')

    def text(root, rel):
        p = os.path.join(root, rel)
        return open(p, encoding='utf-8', errors='replace').read() if os.path.isfile(p) else None

    same = text(unpacked, 'vision/mp_dome.vision') == text(src, 'vision/mp_dome.vision')
    lines.append(f'E2 vision/mp_dome.vision: {"as given" if same else "DIFFERENT"}')
    if not same:
        fails.append('vision')
    row = (text(unpacked, 'soundaliases/mouse_over.csv') or '').splitlines()
    row = row[1].split(',') if len(row) > 1 else []
    ok = len(row) > 24 and row[0] == 'mouse_over' and row[6] == 'cx_examples/chime' and row[24] == 'cx_examples_curve'
    lines.append(f'E3 alias mouse_over -> {row[6] if len(row) > 6 else None}, curve {row[24] if len(row) > 24 else None}')
    if not ok:
        fails.append('alias mouse_over')
    curve = [ln.split() for ln in (text(unpacked, 'soundaliases/cx_examples_curve.vfcurve') or '').splitlines()[3:]]
    want_curve = [ln.split() for ln in text(src, 'soundaliases/cx_examples_curve.vfcurve').splitlines()[3:]]
    ok = [[float(x) for x in p] for p in curve if p] == [[float(x) for x in p] for p in want_curve if p]
    lines.append(f'E3 curve cx_examples_curve: {"as given" if ok else "DIFFERENT"}')
    if not ok:
        fails.append('curve')
    ok = 'loadedsound, cx_examples/chime' in listing
    lines.append(f'E3 loaded sound cx_examples/chime: {"in the zone" if ok else "MISSING"}')
    if not ok:
        fails.append('loadedsound')
    p = os.path.join(unpacked, 'fx/smoke/smoke_grenade_11sec_mp.json')
    ok = os.path.isfile(p) and same_json(json.load(open(p)), json.load(open(os.path.join(src, 'fx/smoke/smoke_grenade_11sec_mp.json'))))
    lines.append(f'E4 fx smoke/smoke_grenade_11sec_mp: {"as given" if ok else "DIFFERENT"}')
    if not ok:
        fails.append('fx')
    ok = 'material, ,gfx_smk_white_atlas' in listing and 'material, gfx_smk_white_atlas' not in listing
    lines.append(f'E4 material gfx_smk_white_atlas: {"a reference (not copied)" if ok else "NOT a reference"}')
    if not ok:
        fails.append('material reference')
    full = [ln for ln in listing.splitlines() if re.match(r'^[a-z]+, [^,]', ln.strip())]
    lines.append(f'full entries {len(full)}: ' + '; '.join(ln.strip() for ln in full))
    return fails, lines


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--oat', required=True)
    p.add_argument('--xma2encode')
    p.add_argument('--out', default=os.path.join(HERE, 'build'))
    a = p.parse_args()
    out = os.path.abspath(a.out)
    linker, unlinker = os.path.join(a.oat, 'Linker.exe'), os.path.join(a.oat, 'Unlinker.exe')
    for f in (linker, unlinker):
        if not os.path.isfile(f):
            sys.exit(f'not found: {f}')
    assets, zone_src, zone, unpacked = (os.path.join(out, d) for d in ('assets', 'zone_source', 'zone', 'unpacked'))
    console = os.path.join(out, 'console', 'mods', MOD)
    for d in (assets, zone, unpacked, console):
        if os.path.isdir(d):
            shutil.rmtree(d)
    shutil.copytree(os.path.join(HERE, 'assets'), assets)
    xma = os.path.join(HERE, 'assets', 'sound', MOD, 'chime.xma')
    if a.xma2encode:
        wav = os.path.join(HERE, 'assets', 'sound', MOD, 'chime.wav')
        rc, text = run([a.xma2encode, wav, '/TargetFile', xma, '/Quality', '60', '/BlockSize', '2'])
        if rc or not os.path.isfile(xma):
            print(text)
            sys.exit('xma2encode failed')
        shutil.copyfile(xma, os.path.join(assets, 'sound', MOD, 'chime.xma'))
    elif not os.path.isfile(xma):
        sys.exit(f'{xma} is missing: give --xma2encode')
    os.remove(os.path.join(assets, 'sound', MOD, 'chime.wav'))  # the zone takes the .xma
    os.makedirs(zone_src, exist_ok=True)
    with open(os.path.join(zone_src, 'mod.zone'), 'w', newline='\n') as f:
        f.write('>game,IW5Xenon\n>language,english\n\n' + '\n'.join(ZONE) + '\n')

    rc, text = run([linker, '--log-file', os.path.join(out, 'linker.log'), '--base-folder', assets,
                    '--asset-search-path', assets, '--source-search-path', zone_src, '--output-folder', zone, 'mod'])
    ff = os.path.join(zone, 'mod.ff')
    last = open(os.path.join(out, 'linker.log'), errors='replace').read().strip().splitlines()[-1:]
    if rc or not os.path.isfile(ff) or not last or not last[0].startswith('Finished with 0 warnings, 0 errors'):
        print(text)
        sys.exit('the Linker failed (see linker.log)')
    rc, listing = run([unlinker, '--list', ff])
    with open(os.path.join(out, 'list.log'), 'w', newline='\n') as f:
        f.write(listing)
    rc2, text = run([unlinker, '-o', unpacked, ff])
    if rc or rc2:
        print(listing + text)
        sys.exit('the Unlinker failed')
    fails, lines = verify(os.path.join(HERE, 'assets'), unpacked, listing)
    lines.append('VERIFY ' + ('OK' if not fails else 'FAILED: ' + '; '.join(fails)))
    with open(os.path.join(out, 'verify.txt'), 'w', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    print('\n'.join(lines))
    if fails:
        sys.exit(1)
    os.makedirs(console)
    shutil.copyfile(ff, os.path.join(console, 'mod.ff'))
    shutil.copytree(os.path.join(HERE, 'loose'), console, dirs_exist_ok=True)
    for root, _dirs, files in os.walk(console):
        for n in sorted(files):
            path = os.path.join(root, n)
            data = open(path, 'rb').read()
            print(f'{os.path.relpath(path, out)}: {len(data)} bytes, SHA-256 {hashlib.sha256(data).hexdigest()}')


if __name__ == '__main__':
    main()
