"""Links a CodXe IW5 mod.ff from a mod folder, with stock assets as references, in one command.

The mod folder holds:
    zone.txt      your own assets, one `type,name` per line (`//` comments allowed), for example `xmodel,my_gun`
    keep.txt      optional: stock assets to copy into mod.ff on purpose, same format
    assets/       your files at their asset paths (xmodel/, model_export/, materials/, images/, xanim/ ...)

Three links, as the proven mods were built:
  0. your own entries alone, with the stock zones loaded (-l): the Linker log names every stock asset they use;
  1. the zone written by mkzone.py: stock assets from the reference zones become `type,,name` references;
  2. only when the zone has script strings: the same link again with the script string list starting with an
     empty entry (the game expects it).
The result is unlinked again, listed, and copied to <out>/mod.ff.

Usage:
    python link_mod.py --oat <OpenAssetTools folder> --mod <mod folder> --load <zone.ff> [--load <zone.ff> ...]
                       --out <console mod folder> [--build <work folder>] [--ref-zones "common_mp;code_post_gfx_mp"]
                       [--menu-permissive]

Example (common_mp.ff and code_post_gfx_mp.ff copied from your own console's zone folder):
    python link_mod.py --oat C:\\tools\\oat-xenon --mod my_gun --load zones\\code_post_gfx_mp.ff
                       --load zones\\common_mp.ff --out my_gun\\build\\console\\my_gun

Warnings stop the build, except one accepted warning: an animation rotation that has no exact packed Xbox form
(OAT stores the nearest one, less than 0.01 degree away). The work folder (default <mod folder>/build/link) must
not exist yet, so an older build is never overwritten. Only the Python standard library is used.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mkzone  # noqa: E402

ACCEPTED = re.compile(r'WARN.*XAnim ".*": \d+ rotation frames have no packed form')


def run(args, log=None):
    r = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace',
                       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    if log:
        with open(log, 'w', encoding='utf8') as f:
            f.write(r.stdout)
    return r.returncode, r.stdout


def entries(path):
    out = []
    if os.path.exists(path):
        for line in open(path, encoding='utf8'):
            line = line.strip()
            if line and not line.startswith('//') and not line.startswith('>'):
                out.append(line)
    return out


def exe(oat, name):
    for n in (name + '.exe', name):
        if os.path.isfile(os.path.join(oat, n)):
            return os.path.join(oat, n)
    sys.exit(f'{name} not found in {oat}')


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--oat', required=True)
    p.add_argument('--mod', required=True)
    p.add_argument('--load', action='append', required=True, help='a stock zone to load (repeat)')
    p.add_argument('--out', required=True, help='folder that gets mod.ff')
    p.add_argument('--build')
    p.add_argument('--ref-zones', default='common_mp;code_post_gfx_mp')
    p.add_argument('--menu-permissive', action='store_true',
                   help="pass --menu-permissive to the Linker: menu files copied from the game can hold expressions "
                        "that the Linker's strict menu parser refuses (a string added to a number, for example)")
    a = p.parse_args()

    mod = os.path.abspath(a.mod)
    build = os.path.abspath(a.build or os.path.join(mod, 'build', 'link'))
    if os.path.exists(build):
        sys.exit(f'{build} exists; give a new --build folder')
    linker, unlinker = exe(a.oat, 'Linker'), exe(a.oat, 'Unlinker')
    own = entries(os.path.join(mod, 'zone.txt'))
    keep = entries(os.path.join(mod, 'keep.txt'))
    if not own:
        sys.exit(f'{mod}/zone.txt lists no assets')
    assets = os.path.join(mod, 'assets').replace('\\', '/')
    paths = [assets, os.path.join(a.oat, 'raw', 'iw5xenon').replace('\\', '/')]  # partclassification.csv for models
    gen = os.path.join(build, 'gen-assets')
    os.makedirs(os.path.join(gen, 'scriptstrings'))

    def link(n, zone_dir, extra=()):
        out = os.path.join(build, f'zone{n}')
        log = os.path.join(build, f'linker{n}.log')
        args = [linker, '--log-file', log, '--base-folder', assets,
                '--asset-search-path', ';'.join(list(extra) + paths), '--source-search-path', zone_dir,
                '--output-folder', out] + (['--menu-permissive'] if a.menu_permissive else [])
        for z in a.load:
            args += ['-l', os.path.abspath(z)]
        args.append('mod')
        rc, _ = run(args, os.path.join(build, f'linker{n}.stdout.txt'))
        lines = open(log, encoding='utf8', errors='replace').read().strip().splitlines() if os.path.exists(log) else ['']
        allowed = [line for line in lines if ACCEPTED.search(line)]
        for line in allowed:
            print('  accepted: ' + line.strip())
        ok = re.match(r'Finished with (\d+) warnings, 0 errors', lines[-1] if lines else '')
        if rc != 0 or not ok or int(ok.group(1)) != len(allowed):
            print(f'link {n} failed (exit {rc}): {lines[-1] if lines else "no log"}')
            for line in lines:
                if 'ERROR' in line or 'WARN' in line:
                    print('  ' + line.rstrip())
            sys.exit(1)
        return os.path.join(out, 'mod.ff')

    zs0 = os.path.join(build, 'zone_source0')
    os.makedirs(zs0)
    with open(os.path.join(zs0, 'mod.zone'), 'w', newline='\n') as f:
        f.write('>game,IW5Xenon\n>language,english\n\n' + '\n'.join(own) + '\n')
    link(0, zs0)

    zs1 = os.path.join(build, 'zone_source')
    os.makedirs(zs1)
    with open(os.path.join(build, 'linker0.log'), encoding='utf8', errors='replace') as f:
        text, refs, copied = mkzone.make_zone(f, own, keep, mkzone.split_list(a.ref_zones))
    with open(os.path.join(zs1, 'mod.zone'), 'w', newline='\n') as f:
        f.write(text)
    print(f'zone: {len(refs)} references, {len(keep)} kept, {len(own)} own, {len(copied)} left for the Linker')
    ff = link(1, zs1)

    unlink1 = os.path.join(build, 'unlink1')
    run([unlinker, '-o', unlink1, ff], os.path.join(build, 'unlinker1.log'))
    ss = os.path.join(unlink1, 'scriptstrings', 'mod.json')
    if os.path.exists(ss):
        j = json.load(open(ss, encoding='utf8'))
        s = j.get('strings', [])
        if s and s[0] is not None:
            j['strings'] = [None] + [x for x in s if x is not None]
            json.dump(j, open(os.path.join(gen, 'scriptstrings', 'mod.json'), 'w', encoding='utf8', newline='\n'),
                      indent=4)
            print(f'script strings: {len(s)}; linking again with the empty first entry')
            ff = link(2, zs1, [gen.replace('\\', '/')])

    run([unlinker, '-o', os.path.join(build, 'unlink-final'), ff], os.path.join(build, 'unlinker-final.log'))
    _, listing = run([unlinker, '--list', ff], os.path.join(build, 'list.log'))
    os.makedirs(a.out, exist_ok=True)
    shutil.copyfile(ff, os.path.join(a.out, 'mod.ff'))
    full = len([line for line in listing.splitlines() if re.match(r'^[a-z]+, [^,]', line)])
    nref = len([line for line in listing.splitlines() if re.match(r'^[a-z]+, ,', line)])
    print(f'{os.path.join(a.out, "mod.ff")}: {os.path.getsize(ff)} bytes, {full} full entries, {nref} references')
    print(f'listing: {os.path.join(build, "list.log")}; unlinked copy: {os.path.join(build, "unlink-final")}')


if __name__ == '__main__':
    main()
