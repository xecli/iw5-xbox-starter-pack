"""Builds the cx_hello mod.ff for CodXe IW5 (Modern Warfare 3, Xbox 360, title update 24).

    python build.py --gsc-tool <gsc-tool.exe> --oat <OpenAssetTools folder> [--out <folder>]

  --gsc-tool  gsc-tool 1.4.10 (https://github.com/xensik/gsc-tool), the script compiler
  --oat       the folder of OpenAssetTools for IW5 Xbox (the one with Linker.exe and Unlinker.exe)
  --out       where the build goes (default: a folder "build" next to this file)

Steps:
  1. every scripts/<name>.gsc is compiled with gsc-tool for IW5 Xbox 360 (-m comp -g iw5 -s xb2);
  2. fix_vectors.py (next to this file) patches the vector constants of every compiled script, then checks them
     again with --check; the build stops if a check fails (log: <out>/fix_vectors.log);
  3. a zone file is written: one line "scriptfile,scripts/<name>" per script;
  4. the OpenAssetTools Linker links the zone into mod.ff (game IW5Xenon);
  5. the OpenAssetTools Unlinker lists the new mod.ff, and the build stops unless every script is in it.
The result is <out>/mod.ff. Copy it to Hdd:\\Games\\Modern Warfare 3\\_codxe\\games\\iw5\\mods\\cx_hello\\mod.ff.

Vector constants such as ( 0, 0, 50 ): gsc-tool 1.4.10 writes a zero byte in front of them where the game's own
compiler writes 0x0F. The game then treats the constant as script heap memory, which can freeze the console.
Step 2 sets that byte. fix_vectors.py comes from the IW5 Xbox Script Collection (xbox/shared-tools).
Only the Python standard library is used.
"""
import argparse
import hashlib
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def run(args, cwd=None):
    r = subprocess.run(args, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace')
    return r.returncode, r.stdout


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--gsc-tool', required=True)
    p.add_argument('--oat', required=True)
    p.add_argument('--out', default=os.path.join(HERE, 'build'))
    a = p.parse_args()
    out = os.path.abspath(a.out)
    linker, unlinker = os.path.join(a.oat, 'Linker.exe'), os.path.join(a.oat, 'Unlinker.exe')
    for f in (a.gsc_tool, linker, unlinker):
        if not os.path.isfile(f):
            sys.exit(f'not found: {f}')
    comp, assets, zone_src, zone = (os.path.join(out, d) for d in ('comp', 'assets', 'zone_source', 'zone'))
    for d in (comp, zone):
        if os.path.isdir(d):
            shutil.rmtree(d)
    for d in (os.path.join(comp, 'scripts'), os.path.join(assets, 'scripts'), zone_src, zone):
        os.makedirs(d, exist_ok=True)

    names = sorted(f[:-4] for f in os.listdir(os.path.join(HERE, 'scripts')) if f.endswith('.gsc'))
    if not names:
        sys.exit('no scripts/*.gsc')
    log = []
    for n in names:
        shutil.copyfile(os.path.join(HERE, 'scripts', n + '.gsc'), os.path.join(comp, 'scripts', n + '.gsc'))
        rc, text = run([os.path.abspath(a.gsc_tool), '-m', 'comp', '-g', 'iw5', '-s', 'xb2', f'scripts/{n}.gsc'],
                       cwd=comp)
        log.append(text)
        found = [os.path.join(comp, 'compiled', 'iw5', n + '.gscbin'),
                 os.path.join(comp, 'compiled', 'iw5', 'scripts', n + '.gscbin')]
        found = [f for f in found if os.path.isfile(f)]
        if rc or 'ERROR' in text or not found:
            print(text)
            sys.exit(f'gsc-tool failed on scripts/{n}.gsc')
        shutil.copyfile(found[0], os.path.join(assets, 'scripts', n + '.gscbin'))
    with open(os.path.join(out, 'gsc-tool.log'), 'w', newline='\n') as f:
        f.write('\n'.join(log))

    # Vector constants: patch the copies that go into mod.ff (gsc-tool's own output stays in comp/), then check.
    fix = os.path.join(HERE, 'fix_vectors.py')
    if not os.path.isfile(fix):
        sys.exit(f'not found: {fix}')
    tool = os.path.abspath(a.gsc_tool)
    bins = [os.path.join(assets, 'scripts', n + '.gscbin') for n in names]
    rc_fix, text_fix = run([sys.executable, '-I', fix, '--no-keep', tool] + bins)
    rc_chk, text_chk = run([sys.executable, '-I', fix, '--check', tool] + bins)
    with open(os.path.join(out, 'fix_vectors.log'), 'w', newline='\n') as f:
        f.write(text_fix + '\n--check\n' + text_chk)
    if rc_fix or rc_chk:
        print(text_fix + text_chk)
        sys.exit('fix_vectors.py failed (see fix_vectors.log)')

    with open(os.path.join(zone_src, 'mod.zone'), 'w', newline='\n') as f:
        f.write('>game,IW5Xenon\n>language,english\n\n' + ''.join(f'scriptfile,scripts/{n}\n' for n in names))

    rc, text = run([linker, '--log-file', os.path.join(out, 'linker.log'), '--base-folder', assets,
                    '--asset-search-path', assets, '--source-search-path', zone_src, '--output-folder', zone, 'mod'])
    ff = os.path.join(zone, 'mod.ff')
    if rc or not os.path.isfile(ff):
        print(text)
        sys.exit('the Linker failed (see linker.log)')
    rc, listing = run([unlinker, '--list', ff])
    with open(os.path.join(out, 'list.log'), 'w', newline='\n') as f:
        f.write(listing)
    lines = {line.strip() for line in listing.splitlines()}
    missing = [n for n in names if f'scriptfile, scripts/{n}' not in lines]
    if rc or missing:
        sys.exit(f'not in mod.ff: {missing} (see list.log)')
    shutil.copyfile(ff, os.path.join(out, 'mod.ff'))
    data = open(os.path.join(out, 'mod.ff'), 'rb').read()
    print(f'{os.path.join(out, "mod.ff")}: {len(data)} bytes, SHA-256 {hashlib.sha256(data).hexdigest()}')
    print('scripts: ' + ', '.join(f'scripts/{n}' for n in names))


if __name__ == '__main__':
    main()
