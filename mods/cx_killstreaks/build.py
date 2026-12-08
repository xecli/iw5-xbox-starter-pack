"""Builds the cx_killstreaks mod for CodXe IW5 (Modern Warfare 3, Xbox 360, title update 24).

    python build.py --oat <OpenAssetTools folder> [--out <folder>]

  --oat   the folder of OpenAssetTools for IW5 Xbox (the one with Linker.exe and Unlinker.exe)
  --out   where the build goes (default: a folder "build" next to this file)

Steps:
  1. assets/ is copied to <out>/assets;
  2. the zone file <out>/zone_source/mod.zone is written: one line, "stringtable,mp/killstreaktable.csv";
  3. the OpenAssetTools Linker links it into mod.ff (game IW5Xenon);
  4. the Unlinker unpacks the new mod.ff, and the build stops unless the table reads back as given;
  5. <out>/console/mods/cx_killstreaks/ gets mod.ff.
Copy that folder to Hdd:\\Games\\Modern Warfare 3\\_codxe\\games\\iw5\\mods\\cx_killstreaks\\.
Only the Python standard library is used.
"""
import argparse
import csv
import hashlib
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = 'cx_killstreaks'
TABLE = 'mp/killstreaktable.csv'


def run(args, cwd=None):
    r = subprocess.run(args, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace')
    return r.returncode, r.stdout


def rows(path):
    with open(path, encoding='utf-8', newline='') as f:
        return [r for r in csv.reader(f) if r]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--oat', required=True)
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
    os.makedirs(zone_src, exist_ok=True)
    with open(os.path.join(zone_src, 'mod.zone'), 'w', newline='\n') as f:
        f.write(f'>game,IW5Xenon\n>language,english\n\n// the killstreak table, under its stock name\nstringtable,{TABLE}\n')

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

    want, got_path = rows(os.path.join(HERE, 'assets', TABLE)), os.path.join(unpacked, TABLE)
    got = rows(got_path) if os.path.isfile(got_path) else []
    uav = [r for r in got if len(r) > 5 and r[1] == 'uav']
    lines = [f'{TABLE}: {"read back as given" if got == want else "DIFFERENT"}, {len(got)} rows',
             f'uav row: costs {uav[0][4] if uav else None} kills']
    fails = [] if got == want and uav and uav[0][4] == '2' else ['table']
    lines.append('VERIFY ' + ('OK' if not fails else 'FAILED'))
    with open(os.path.join(out, 'verify.txt'), 'w', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    print('\n'.join(lines))
    if fails:
        sys.exit(1)
    os.makedirs(console)
    shutil.copyfile(ff, os.path.join(console, 'mod.ff'))
    data = open(os.path.join(console, 'mod.ff'), 'rb').read()
    print(f'{os.path.relpath(os.path.join(console, "mod.ff"), out)}: {len(data)} bytes, '
          f'SHA-256 {hashlib.sha256(data).hexdigest()}')


if __name__ == '__main__':
    main()
