"""Builds one .gsc into a .gscbin that CodXe IW5 can load, in one step.

    python tools/build_script.py --gsc-tool <gsc-tool.exe> <file.gsc> --out <mod folder> [--as <game path>]

  <file.gsc>   the script; its game path is taken from the folders in its path, starting at maps/ or scripts/
               (for example .../maps/mp/gametypes/war.gsc is the script maps/mp/gametypes/war)
  --gsc-tool   gsc-tool 1.4.10 (https://github.com/xensik/gsc-tool), the script compiler
  --as         the game path when the file's own path does not show it, e.g. --as maps/mp/gametypes/war
  --out        the mod folder the .gscbin goes into, at its game path (for example
               <out>/maps/mp/gametypes/war.gscbin). Copy that folder to _codxe\\games\\iw5\\mods\\<mod>\\.

Steps:
  1. gsc-tool compiles the script for IW5 Xbox 360 (-m comp -g iw5 -s xb2);
  2. fix_vectors.py sets the flag byte gsc-tool leaves at zero in front of vector constants such as ( 0, 0, 50 ),
     then checks the file again; the build stops if a check fails. Without this step the game takes the constant
     for script memory, and the console can freeze or crash;
  3. the .gscbin is written to its game path under --out, and its size and SHA-256 are printed.
Only the Python standard library is used.
"""
import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIX = os.path.join(ROOT, 'mods', 'cx_hello', 'fix_vectors.py')  # in the repository
if not os.path.isfile(FIX):
    FIX = os.path.join(ROOT, 'source', 'cx_hello', 'fix_vectors.py')  # in the release zip


def game_path(path):
    parts = os.path.abspath(path).replace('\\', '/').split('/')
    for i, p in enumerate(parts):
        if p.lower() in ('maps', 'scripts'):
            return '/'.join(parts[i:])
    sys.exit(f'{path}: its path has no maps/ or scripts/ folder, so its game path is not known')


def run(args, cwd=None):
    r = subprocess.run(args, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace')
    return r.returncode, r.stdout


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('source')
    p.add_argument('--gsc-tool', required=True)
    p.add_argument('--out', required=True)
    p.add_argument('--as', dest='as_path')
    a = p.parse_args()
    if not os.path.isfile(a.source):
        sys.exit(f'not found: {a.source}')
    if a.as_path:
        rel = a.as_path.replace('\\', '/').strip('/')
        if not rel.lower().endswith('.gsc'):
            rel += '.gsc'
    else:
        rel = game_path(a.source)
    if not rel.lower().endswith('.gsc'):
        sys.exit(f'{a.source}: not a .gsc file')
    name = os.path.basename(rel)[:-4]

    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(os.path.join(tmp, os.path.dirname(rel)), exist_ok=True)
        shutil.copyfile(a.source, os.path.join(tmp, rel))
        rc, text = run([os.path.abspath(a.gsc_tool), '-m', 'comp', '-g', 'iw5', '-s', 'xb2', rel], cwd=tmp)
        built = os.path.join(tmp, 'compiled', 'iw5', name + '.gscbin')
        if rc or 'ERROR' in text or not os.path.isfile(built):
            print(text)
            sys.exit('gsc-tool failed')
        rc, text = run([sys.executable, '-I', FIX, '--no-keep', os.path.abspath(a.gsc_tool), built])
        print(text.strip())
        if rc:
            sys.exit('fix_vectors.py failed')
        rc, text = run([sys.executable, '-I', FIX, '--check', os.path.abspath(a.gsc_tool), built])
        print(text.strip())
        if rc:
            sys.exit('fix_vectors.py --check failed: the file is not written')
        dest = os.path.join(os.path.abspath(a.out), rel[:-4] + '.gscbin')
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copyfile(built, dest)

    data = open(dest, 'rb').read()
    print(f'{dest}: {len(data)} bytes, SHA-256 {hashlib.sha256(data).hexdigest()}')
    print(f'codxe.log at the next launch: "script {rel[:-4]} read: ... bytes of bytecode"')


if __name__ == '__main__':
    main()
