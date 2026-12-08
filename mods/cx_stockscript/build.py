"""Builds the cx_stockscript mod.ff for CodXe IW5 (Modern Warfare 3, Xbox 360, title update 24).

    python build.py --gsc-tool <gsc-tool.exe> --oat <OpenAssetTools folder> [--out <folder>]

  --gsc-tool  gsc-tool 1.4.10 (https://github.com/xensik/gsc-tool), the script compiler
  --oat       the folder of OpenAssetTools for IW5 Xbox (the one with Linker.exe and Unlinker.exe)
  --out       where the build goes (default: a folder "build" next to this file)

Steps:
  1. scripts/maps/mp/gametypes/war.gsc (the game's Team Deathmatch script with one change) is compiled with
     gsc-tool for IW5 Xbox 360 (-m comp -g iw5 -s xb2);
  2. fix_vectors.py (next to this file) patches the vector constants of the compiled script, then checks them again
     with --check; the build stops if a check fails (log: <out>/fix_vectors.log);
  3. a zone file is written with the line "scriptfile,maps/mp/gametypes/war": the stock name, so the game uses
     this script in place of its own;
  4. the OpenAssetTools Linker links the zone into mod.ff (game IW5Xenon);
  5. the Unlinker unpacks the new mod.ff, gsc-tool decompiles the script in it, and the build stops unless the
     result is the same as the decompiled compile of step 1.
The result is <out>/mod.ff. Copy it to Hdd:\\Games\\Modern Warfare 3\\_codxe\\games\\iw5\\mods\\cx_stockscript\\mod.ff.
Only the Python standard library is used.
"""
import argparse
import hashlib
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = 'maps/mp/gametypes/war'
MARKER = 'Team Deathmatch script replaced by cx_stockscript'


def run(args, cwd=None):
    r = subprocess.run(args, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace')
    return r.returncode, r.stdout


def decompile(tool, gscbin, work):
    """gsc-tool source of a compiled script (the file as gsc-tool writes it, or as the Unlinker writes it: the
    script name and a zero byte in front, which gsc-tool's own files have as "GSC" and a zero byte)."""
    data = open(gscbin, 'rb').read()
    if not data.startswith(b'GSC\0'):
        data = b'GSC\0' + data[data.index(b'\0') + 1:]
    if os.path.isdir(work):
        shutil.rmtree(work)
    os.makedirs(work)
    open(os.path.join(work, 'war.gscbin'), 'wb').write(data)
    rc, text = run([tool, '-m', 'decomp', '-g', 'iw5', '-s', 'xb2', 'war.gscbin'], cwd=work)
    src = os.path.join(work, 'decompiled', 'iw5', 'war.gsc')
    if rc or not os.path.isfile(src):
        print(text)
        sys.exit(f'gsc-tool could not decompile {gscbin}')
    return open(src, encoding='utf-8', errors='replace').read()


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--gsc-tool', required=True)
    p.add_argument('--oat', required=True)
    p.add_argument('--out', default=os.path.join(HERE, 'build'))
    a = p.parse_args()
    out = os.path.abspath(a.out)
    tool = os.path.abspath(a.gsc_tool)
    linker, unlinker = os.path.join(a.oat, 'Linker.exe'), os.path.join(a.oat, 'Unlinker.exe')
    for f in (tool, linker, unlinker):
        if not os.path.isfile(f):
            sys.exit(f'not found: {f}')
    comp, assets, zone_src, zone, unpacked = (os.path.join(out, d)
                                              for d in ('comp', 'assets', 'zone_source', 'zone', 'unpacked'))
    for d in (comp, assets, zone, unpacked):
        if os.path.isdir(d):
            shutil.rmtree(d)
    for d in (comp, os.path.join(assets, os.path.dirname(SCRIPT)), zone_src, zone):
        os.makedirs(d, exist_ok=True)

    shutil.copyfile(os.path.join(HERE, 'scripts', SCRIPT + '.gsc'), os.path.join(comp, 'war.gsc'))
    rc, text = run([tool, '-m', 'comp', '-g', 'iw5', '-s', 'xb2', 'war.gsc'], cwd=comp)
    with open(os.path.join(out, 'gsc-tool.log'), 'w', newline='\n') as f:
        f.write(text)
    built = os.path.join(comp, 'compiled', 'iw5', 'war.gscbin')
    if rc or 'ERROR' in text or not os.path.isfile(built):
        print(text)
        sys.exit(f'gsc-tool failed on scripts/{SCRIPT}.gsc')
    gscbin = os.path.join(assets, SCRIPT + '.gscbin')
    shutil.copyfile(built, gscbin)

    # Vector constants: patch the copy that goes into mod.ff (gsc-tool's own output stays in comp/), then check.
    fix = os.path.join(HERE, 'fix_vectors.py')
    if not os.path.isfile(fix):
        sys.exit(f'not found: {fix}')
    rc_fix, text_fix = run([sys.executable, '-I', fix, '--no-keep', tool, gscbin])
    rc_chk, text_chk = run([sys.executable, '-I', fix, '--check', tool, gscbin])
    with open(os.path.join(out, 'fix_vectors.log'), 'w', newline='\n') as f:
        f.write(text_fix + '\n--check\n' + text_chk)
    if rc_fix or rc_chk:
        print(text_fix + text_chk)
        sys.exit('fix_vectors.py failed (see fix_vectors.log)')

    with open(os.path.join(zone_src, 'mod.zone'), 'w', newline='\n') as f:
        f.write(f'>game,IW5Xenon\n>language,english\n\n// the stock Team Deathmatch script, under its own name\n'
                f'scriptfile,{SCRIPT}\n')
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
    back = os.path.join(unpacked, SCRIPT + '.gscbin')
    if rc or rc2 or f'scriptfile, {SCRIPT}' not in {ln.strip() for ln in listing.splitlines()} \
            or not os.path.isfile(back):
        print(listing + text)
        sys.exit(f'scriptfile {SCRIPT} is not in mod.ff (see list.log)')
    want = decompile(tool, gscbin, os.path.join(out, 'check', 'built'))
    got = decompile(tool, back, os.path.join(out, 'check', 'modff'))
    lines = [f'{SCRIPT}: {"reads back as built" if got == want else "DIFFERENT"}',
             f'marker line: {"in the script" if MARKER in got else "MISSING"}']
    ok = got == want and MARKER in got
    lines.append('VERIFY ' + ('OK' if ok else 'FAILED'))
    with open(os.path.join(out, 'verify.txt'), 'w', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    print('\n'.join(lines))
    if not ok:
        sys.exit(1)
    shutil.copyfile(ff, os.path.join(out, 'mod.ff'))
    data = open(os.path.join(out, 'mod.ff'), 'rb').read()
    print(f'{os.path.join(out, "mod.ff")}: {len(data)} bytes, SHA-256 {hashlib.sha256(data).hexdigest()}')


if __name__ == '__main__':
    main()
