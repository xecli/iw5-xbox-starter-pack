"""Builds the cx_surfacefx mod for CodXe IW5 (Modern Warfare 3, Xbox 360, title update 24).

    python build.py --oat <OpenAssetTools folder> --zones <zone folder> [--out <folder>]

  --oat    the folder of OpenAssetTools for IW5 Xbox (the one with Linker.exe and Unlinker.exe)
  --zones  a folder with code_post_gfx_mp.ff and common_mp.ff copied from your own console (the Linker loads them,
           so the stock assets the surface effects table uses become references instead of copies)
  --out    where the build goes (default: a folder "build" next to this file)

The surface effects table (the asset with the empty name), under its stock name: every effect the game plays
where an empty case comes to rest is the stock spark burst misc/spark_death.

Steps:
  1. zone.txt and assets/ are copied to <out>/mod;
  2. tools/zone/link_mod.py links them into mod.ff (stock assets as references);
  3. the Unlinker lists the new mod.ff, and the build stops unless its own assets are exactly zone.txt's lines;
  4. the unpacked surface effects table is compared with assets/surfacefx/.json, and the build stops unless it reads back as given
     and holds the changed value(s) below;
  5. <out>/console/mods/cx_surfacefx/mod.ff is written.
Copy that folder to Hdd:\\Games\\Modern Warfare 3\\_codxe\\games\\iw5\\mods\\cx_surfacefx\\.
Only the Python standard library is used.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(HERE, '..', '..', 'tools')  # mods/<mod> in the repository, source/<mod> in the release zip
MOD = 'cx_surfacefx'
ASSET = 'surfacefx/.json'  # the one asset file, relative to assets/
FORMAT = 'json'  # 'json' (an OpenAssetTools JSON file) or 'info' (a game info string: NAME\key\value\key\value...)
# the changed values the build checks in the unpacked mod.ff (edit these when you change the asset)
CHANGED = {'table/2/default': 'misc/spark_death', 'table/3/concrete': 'misc/spark_death', 'table/3/metal': 'misc/spark_death'}


def run(args):
    r = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace')
    return r.returncode, r.stdout


def own_assets(listing):
    """the lines of an Unlinker listing that are assets of the zone itself (references read 'type, ,name');
    an asset with an empty name, such as the surface effects table, is listed as 'surfacefx, '"""
    out = []
    for line in listing.splitlines():
        line = line.lstrip()
        line = line if line.endswith(', ') else line.strip()
        if ', ' in line and ', ,' not in line and not line.startswith(('Loaded', 'Unloaded', 'Zone', 'Finished')):
            out.append(line)
    return out


def expected():
    """zone.txt's own lines written as the Unlinker lists them ("" stands for the empty name)"""
    out = []
    for line in open(os.path.join(HERE, 'zone.txt'), encoding='utf8'):
        line = line.strip()
        if line and not line.startswith('//') and ',,' not in line:
            kind, name = line.split(',', 1)
            out.append(f'{kind}, {"" if name == chr(34) * 2 else name}')
    return out


def read(path):
    """the asset as a dict: JSON without OpenAssetTools' "_game" field, or an info string's key/value pairs"""
    text = open(path, encoding='utf8').read()
    if FORMAT == 'json':
        j = json.loads(text)
        j.pop('_game', None)
        return j
    t = text.strip().split('\\')
    return dict(zip(t[1::2], t[2::2]))


def value(d, key):
    """a value by its path: 'fireTimersScale', or 'table/3/concrete' for a nested one"""
    for k in key.split('/'):
        d = d[int(k)] if isinstance(d, list) else d[k]
    return d


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--oat', required=True)
    p.add_argument('--zones', required=True)
    p.add_argument('--out', default=os.path.join(HERE, 'build'))
    a = p.parse_args()
    out = os.path.abspath(a.out)
    unlinker = os.path.join(a.oat, 'Unlinker.exe')
    zones = [os.path.join(a.zones, z) for z in ('code_post_gfx_mp.ff', 'common_mp.ff')]
    for f in [os.path.join(a.oat, 'Linker.exe'), unlinker] + zones:
        if not os.path.isfile(f):
            sys.exit(f'not found: {f}')
    mod, link, console = (os.path.join(out, d) for d in ('mod', 'link', os.path.join('console', 'mods', MOD)))
    for d in (mod, link, console):
        if os.path.isdir(d):
            shutil.rmtree(d)
    shutil.copytree(os.path.join(HERE, 'assets'), os.path.join(mod, 'assets'))
    shutil.copyfile(os.path.join(HERE, 'zone.txt'), os.path.join(mod, 'zone.txt'))

    args = [sys.executable, os.path.join(TOOLS, 'zone', 'link_mod.py'), '--oat', a.oat, '--mod', mod,
            '--out', console, '--build', link]
    for z in zones:
        args += ['--load', z]
    rc, text = run(args)
    print(text.strip())
    ff = os.path.join(console, 'mod.ff')
    if rc or not os.path.isfile(ff):
        sys.exit('the link failed (see the lines above and ' + link + ')')
    rc, listing = run([unlinker, '--list', ff])
    with open(os.path.join(out, 'list.log'), 'w', newline='\n') as f:
        f.write(listing)
    got = own_assets(listing)
    own = expected()
    missing = [x for x in own if x not in got]
    extra = [x for x in got if x not in own]
    lines = [f'own assets in mod.ff: {len(got)} (expected {len(own)})']
    lines += [f'  missing: {x}' for x in missing] + [f'  not expected: {x}' for x in extra]
    fails = missing + extra + (['listing'] if rc else [])

    back = os.path.join(link, 'unlink-final', ASSET)
    given = read(os.path.join(HERE, 'assets', ASSET))
    unpacked = read(back) if os.path.isfile(back) else None
    lines.append(f'{ASSET}: ' + ('read back as given' if unpacked == given else
                                 'MISSING' if unpacked is None else 'DIFFERENT'))
    if unpacked != given:
        fails.append(ASSET)
    for key, want in CHANGED.items():
        have = value(unpacked, key) if unpacked is not None else None
        same = have is not None and str(have) == str(want)
        lines.append(f'  {key} = {have}' + ('' if same else f' (expected {want})'))
        if not same:
            fails.append(key)
    lines.append('VERIFY ' + ('OK' if not fails else 'FAILED'))
    with open(os.path.join(out, 'verify.txt'), 'w', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    print('\n'.join(lines))
    if fails:
        sys.exit(1)
    data = open(ff, 'rb').read()
    print(f'console/mods/{MOD}/mod.ff: {len(data)} bytes, SHA-256 {hashlib.sha256(data).hexdigest()}')


if __name__ == '__main__':
    main()
