"""One command from outside animations (Mixamo FBX or BVH) to a CodXe IW5 mod.ff that replaces stock MW3 multiplayer
player animations by name.

Usage:
    python anim_pack.py <pack.json> <build folder>

pack.json (relative paths are taken from the folder of the pack file):
{
  "blender": "C:/Program Files/Blender Foundation/Blender 4.5/blender.exe",
  "skeleton": "skeleton.json",               made once with skeleton.py from a stock body glb of your own dump
  "stock_xanim": "dump/common_mp/xanim",      optional: the stock animations from your own dump (for the weapon grip)
  "oat": "C:/tools/oat-xenon",                optional: OpenAssetTools folder; with "load", the mod is linked too
  "load": ["zones/code_post_gfx_mp.ff", "zones/common_mp.ff"],
  "defaults": {"map": "mixamo", "loop": true, "root": "lock", "blend": 8},
  "anims": [
    {"source": "anims/Idle.fbx", "target": "pb_stand_alert"},
    {"source": "anims/walk.bvh", "target": "pb_crouch_alert", "map": "cmu_bvh", "start": 0.2, "rest_frame": 0}
  ]
}
Per animation: source, target (the stock animation it replaces), and optionally map (a file in bonemaps/ without
.json, or a path), loop, root (lock, xy0 or free), blend (loop blend frames), start and end (seconds), lift (inches
added to the height), rest_frame (a source frame to use as the rest pose; CMU BVH: 0), fps (default 30), grip (a
stock animation whose weapon tags are kept; default: stock_xanim/<target>; "" for none).

Steps for each animation: Blender (headless) bakes the source (blender_bake.py), retarget.py writes the compiled
animation to <build>/mod/assets/xanim/<target>. <build>/mod/zone.txt lists them. With "oat" and "load", link_mod.py
links <build>/mod into <build>/console/mod.ff and every animation is read back from the linked file and compared with
what was written. The build folder must not exist yet.

Example:
    python anim_pack.py my_idles.json build_idles
Then copy build_idles/console/mod.ff to _codxe/games/iw5/mods/<your mod>/ on the console and add the mod to
"base_mods" in codxe.json.

Needs Blender 4.x (free, blender.org) and numpy.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import xanimraw  # noqa: E402

PY = [sys.executable]


def run(args, log):
    r = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace',
                       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    with open(log, 'w', encoding='utf8') as f:
        f.write(r.stdout)
    if r.returncode:
        print(r.stdout[-3000:])
        sys.exit(f'failed (exit {r.returncode}): {os.path.basename(args[1] if len(args) > 1 else args[0])}; log {log}')
    return r.stdout


def main():
    if len(sys.argv) != 3 or sys.argv[1] in ('-h', '--help'):
        print(__doc__)
        sys.exit(0 if len(sys.argv) > 1 else 1)
    pack_path, build = sys.argv[1], os.path.abspath(sys.argv[2])
    if os.path.exists(build):
        sys.exit(f'{build} exists; use a new build folder')
    base = os.path.dirname(os.path.abspath(pack_path))
    pk = json.load(open(pack_path, encoding='utf8'))

    def rel(p):
        return p if os.path.isabs(p) else os.path.normpath(os.path.join(base, p))

    defaults = pk.get('defaults', {})
    entries = [dict(e) for e in pk.get('anims', [])]
    if not entries:
        sys.exit('the pack lists no animations')
    targets = [e['target'] for e in entries]
    if len(set(targets)) != len(targets):
        sys.exit(f'a target appears twice: {targets}')
    skel = rel(pk['skeleton'])
    adir = os.path.join(build, 'mod', 'assets', 'xanim')
    for d in ('baked', 'logs', 'reports'):
        os.makedirs(os.path.join(build, d))
    os.makedirs(adir)
    rows = []
    for e in entries:
        o = {**defaults, **e}
        src, t = rel(o['source']), o['target']
        npz = os.path.join(build, 'baked', t + '.npz')
        run([rel(pk['blender']), '--background', '--factory-startup', '--python', os.path.join(HERE, 'blender_bake.py'),
             '--', src, npz, '--fps', str(o.get('fps', 30))], os.path.join(build, 'logs', f'bake-{t}.txt'))
        if not os.path.exists(npz):
            sys.exit(f'the bake of {src} wrote nothing; see logs/bake-{t}.txt')
        mp = o.get('map', 'mixamo')
        mp = rel(mp) if mp.endswith('.json') else os.path.join(HERE, 'bonemaps', mp + '.json')
        out = os.path.join(adir, t)
        args = PY + [os.path.join(HERE, 'retarget.py'), npz, mp, skel, out, '--root', o.get('root', 'lock'),
                     '--blend', str(o.get('blend', 8)), '--report', os.path.join(build, 'reports', t + '.json')]
        args.append('--loop' if o.get('loop', True) else '--no-loop')
        for k in ('start', 'end'):
            if k in o:
                args += [f'--{k}', str(o[k])]
        grip = o.get('grip', os.path.join(rel(pk['stock_xanim']), t) if pk.get('stock_xanim') else '')
        if grip:
            if not os.path.exists(rel(grip)):
                sys.exit(f'{t}: no stock animation {grip} for the weapon grip (give "grip": "<file>" or "grip": "")')
            args += ['--grip', rel(grip)]
        if 'lift' in o:
            args += ['--lift', str(o['lift'])]
        if 'rest_frame' in o:
            args += ['--rest-frame', str(o['rest_frame'])]
        print(run(args, os.path.join(build, 'logs', f'retarget-{t}.txt')).strip().splitlines()[-1])
        rows.append((t, src, out))
    with open(os.path.join(build, 'mod', 'zone.txt'), 'w', encoding='utf8', newline='\n') as f:
        f.write('// stock animations replaced by name\n' + ''.join(f'xanim,{t}\n' for t, _s, _o in rows))
    if not (pk.get('oat') and pk.get('load')):
        print(f'animations written to {adir}; zone list {os.path.join(build, "mod", "zone.txt")}')
        print('add "oat" and "load" to the pack to link mod.ff as well, or run ../zone/link_mod.py on the mod folder')
        return
    link = PY + [os.path.join(HERE, '..', 'zone', 'link_mod.py'), '--oat', rel(pk['oat']), '--mod',
                 os.path.join(build, 'mod'), '--out', os.path.join(build, 'console'),
                 '--build', os.path.join(build, 'link')]
    for z in pk['load']:
        link += ['--load', rel(z)]
    print(run(link, os.path.join(build, 'logs', 'link.txt')).strip().splitlines()[-2])
    unl = os.path.join(build, 'link', 'unlink-final', 'xanim')
    for t, src, out in rows:
        cmp_txt = run(PY + [os.path.join(HERE, 'compare_anims.py'), out, os.path.join(unl, t)],
                      os.path.join(build, 'logs', f'compare-{t}.txt'))
        line = next(x for x in cmp_txt.splitlines() if x.startswith('max rotation diff'))
        a = xanimraw.read(out)
        print(f'{t} ({os.path.basename(src)}): {a.loop_frames} frames, {len(a.bones)} bones; read back from mod.ff: '
              f'{line}')
    print(f'console file: {os.path.join(build, "console", "mod.ff")}')


if __name__ == '__main__':
    main()
