"""Builds the cx_menusound mod for CodXe IW5 (Modern Warfare 3, Xbox 360, title update 24).

    python build.py --oat <OpenAssetTools folder> [--xma2encode <xma2encode.exe>] [--out <folder>]

  --oat         the folder of OpenAssetTools for IW5 Xbox (the one with Linker.exe and Unlinker.exe)
  --xma2encode  the XMA encoder of the Xbox 360 SDK (not included, not a public download). Only needed after you
                replace assets/sound/cx_menusound/chime.wav: without it the chime.xma next to the .wav is used.
  --out         where the build goes (default: a folder "build" next to this file)

One sound swap: the menu cursor sound (alias mouse_over) plays a new chime. Steps:
  1. assets/ is copied to <out>/assets (and chime.wav encoded to chime.xma if --xma2encode is given);
  2. the zone file <out>/zone_source/mod.zone is written (ZONE below);
  3. the OpenAssetTools Linker links it into mod.ff (game IW5Xenon);
  4. the Unlinker lists and unpacks the new mod.ff, and the build stops unless the alias, the curve and the sound
     read back as given;
  5. <out>/console/mods/cx_menusound/mod.ff is written.
Copy that folder to Hdd:\\Games\\Modern Warfare 3\\_codxe\\games\\iw5\\mods\\cx_menusound\\.
Only the Python standard library is used.
"""
import argparse
import hashlib
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = 'cx_menusound'
ZONE = ['// the falloff curve, the new sound, then the alias that plays it',
        'soundcurve,cx_menusound_curve', 'loadedsound,cx_menusound/chime', 'sound,mouse_over']


def run(args):
    r = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace')
    return r.returncode, r.stdout


def text(root, rel):
    p = os.path.join(root, rel)
    return open(p, encoding='utf-8', errors='replace').read() if os.path.isfile(p) else None


def verify(src, unpacked, listing):
    fails, lines = [], []
    row = (text(unpacked, 'soundaliases/mouse_over.csv') or '').splitlines()
    row = row[1].split(',') if len(row) > 1 else []
    ok = len(row) > 24 and row[0] == 'mouse_over' and row[6] == 'cx_menusound/chime' and row[24] == 'cx_menusound_curve'
    lines.append(f'alias mouse_over -> {row[6] if len(row) > 6 else None}, curve {row[24] if len(row) > 24 else None}')
    if not ok:
        fails.append('alias mouse_over')
    got = [ln.split() for ln in (text(unpacked, 'soundaliases/cx_menusound_curve.vfcurve') or '').splitlines()[3:]]
    want = [ln.split() for ln in text(src, 'soundaliases/cx_menusound_curve.vfcurve').splitlines()[3:]]
    ok = [[float(x) for x in p] for p in got if p] == [[float(x) for x in p] for p in want if p]
    lines.append(f'curve cx_menusound_curve: {"as given" if ok else "DIFFERENT"}')
    if not ok:
        fails.append('curve')
    ok = 'loadedsound, cx_menusound/chime' in listing
    lines.append(f'loaded sound cx_menusound/chime: {"in the zone" if ok else "MISSING"}')
    if not ok:
        fails.append('loadedsound')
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
        rc, out_text = run([a.xma2encode, wav, '/TargetFile', xma, '/Quality', '60', '/BlockSize', '2'])
        if rc or not os.path.isfile(xma):
            print(out_text)
            sys.exit('xma2encode failed')
        shutil.copyfile(xma, os.path.join(assets, 'sound', MOD, 'chime.xma'))
    elif not os.path.isfile(xma):
        sys.exit(f'{xma} is missing: give --xma2encode')
    os.remove(os.path.join(assets, 'sound', MOD, 'chime.wav'))  # the zone takes the .xma
    os.makedirs(zone_src, exist_ok=True)
    with open(os.path.join(zone_src, 'mod.zone'), 'w', newline='\n') as f:
        f.write('>game,IW5Xenon\n>language,english\n\n' + '\n'.join(ZONE) + '\n')

    rc, out_text = run([linker, '--log-file', os.path.join(out, 'linker.log'), '--base-folder', assets,
                        '--asset-search-path', assets, '--source-search-path', zone_src, '--output-folder', zone, 'mod'])
    ff = os.path.join(zone, 'mod.ff')
    last = open(os.path.join(out, 'linker.log'), errors='replace').read().strip().splitlines()[-1:]
    if rc or not os.path.isfile(ff) or not last or not last[0].startswith('Finished with 0 warnings, 0 errors'):
        print(out_text)
        sys.exit('the Linker failed (see linker.log)')
    rc, listing = run([unlinker, '--list', ff])
    with open(os.path.join(out, 'list.log'), 'w', newline='\n') as f:
        f.write(listing)
    rc2, out_text = run([unlinker, '-o', unpacked, ff])
    if rc or rc2:
        print(listing + out_text)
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
    data = open(ff, 'rb').read()
    print(f'console/mods/{MOD}/mod.ff: {len(data)} bytes, SHA-256 {hashlib.sha256(data).hexdigest()}')


if __name__ == '__main__':
    main()
