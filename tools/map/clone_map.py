"""Makes a new custom map from an existing one: copies its Unlinker dump under a new name, adds spawn points if you
want, links it with OpenAssetTools and packages it with MapPackager, ready for the usermaps folder.

Start from a map you may share, such as the Starter Pack's Test Room (mp_testroom): dump it, run this tool, and you
get mp_<yours> with its own name, loading screen, menu text and spawn points. This is how the Starter Pack's test
maps were copied. It does not make new geometry: the world, the collision and the lighting stay those of the
source map.

Steps:
  1. every file of the dump is copied with the old map name replaced by the new one, in file names and in text files
     (.json, .zone, .csv, .ents, .str); the dumped map script (.gscbin) gets the new name in its header; a binary
     file that holds the old name stops the tool (nothing is guessed);
  2. optional: spawn points from a CSV file are added to the entity text, and the clip map's entity text length
     (numEntityChars) is set to match;
  3. the Linker builds <new>.ff (stock assets stay references into the zones given with --load);
  4. MapPackager makes the package from <new>.ff, map.json (name, description, modes) and the pictures; without
     --images a plain dark loading screen is made;
  5. Unlinker --list of every packaged zone: the new name must be there, the old one gone.

Usage:
    python clone_map.py --dump <Unlinker dump folder> --old <old map name> --new <new map name>
                        --oat <OpenAssetTools folder> --load <common_mp.ff> [--load <code_post_gfx_mp.ff>]
                        --out <work folder> [--title "My Room"] [--description "..."] [--modes "dm war conf"]
                        [--images <folder>] [--spawns <spawns.csv>] [--teams sas_urban,opforce_henchmen]
    python clone_map.py --self-test

Example (Test Room dumped with `Unlinker.exe -o dump_testroom mp_testroom.ff`):
    python clone_map.py --dump dump_testroom --old mp_testroom --new mp_myroom --oat C:\\tools\\oat-xenon
        --load zones\\common_mp.ff --load zones\\code_post_gfx_mp.ff --out build_myroom --title "My Room"
        --modes "dm war conf" --spawns my_spawns.csv --teams sas_urban,opforce_henchmen
The console files are written to <out>/usermaps/<new> (<new>.ff, <new>_load.ff, <new>_preview.ff, map.arena,
<new>.modes): copy that folder to _codxe/games/iw5/usermaps/ on the console.

spawns.csv, one spawn point per line (x y z in game units, yaw in degrees; lines starting with # are skipped):
    mp_tdm_spawn_allies_start,-160,-64,16,90
    mp_tdm_spawn_axis_start,-160,64,16,270
    mp_tdm_spawn,0,-128,16,90
    mp_dm_spawn,192,192,16,225
The entity keys are the game's script string numbers (708 classname, 709 origin, 717 angles, as in the stock maps);
--keys changes them if your map's entity text uses others.

--images: a folder with any of loadscreen_<new>.png (1280x720), preview_<new>.png (324x184),
preview_<new>_lobby.png (512x256) and preview_<new>_vote.png (512x128); names with the old map name are renamed.

Only the Python standard library is used.
"""
import argparse
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib

TEXT = ('.json', '.zone', '.csv', '.ents', '.str')
LOADSCREEN_SIZE = (1280, 720)


def run(args, log):
    r = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace',
                       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    with open(log, 'w', encoding='utf-8') as out:
        out.write(' '.join(args) + '\n' + r.stdout + '\nexit %d\n' % r.returncode)
    if r.returncode:
        raise SystemExit('failed (exit %d): see %s' % (r.returncode, log))
    return r.stdout


def copy_renamed(dump, target, old, new):
    """Copies the dump with the map name changed; returns the number of files."""
    count = 0
    for folder, _dirs, files in os.walk(dump):
        for name in files:
            source = os.path.join(folder, name)
            rel = os.path.relpath(source, dump).replace(old, new)
            out = os.path.join(target, rel)
            os.makedirs(os.path.dirname(out), exist_ok=True)
            data = open(source, 'rb').read()
            if name.endswith(TEXT):
                data = data.replace(old.encode(), new.encode())
            elif name.endswith('.gscbin'):
                end = data.index(b'\0')  # a dumped script starts with its asset name and a NUL
                data = data[:end].replace(old.encode(), new.encode()) + data[end:]
                if old.encode() in data[end:]:
                    raise SystemExit('%s holds the old map name inside the compiled script' % source)
            elif old.encode() in data:
                raise SystemExit('%s holds the old map name in binary data; rename it by hand first' % source)
            with open(out, 'wb') as f:
                f.write(data)
            count += 1
    return count


def read_spawns(path):
    out = []
    for n, line in enumerate(open(path, encoding='utf-8'), 1):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        parts = [p.strip() for p in line.split(',')]
        if len(parts) != 5:
            raise SystemExit('%s line %d: give classname,x,y,z,yaw' % (path, n))
        out.append((parts[0], float(parts[1]), float(parts[2]), float(parts[3]), float(parts[4])))
    return out


def num(v):
    return ('%d' % v) if float(v).is_integer() else ('%g' % v)


def add_spawns(source, new, spawns, keys):
    """Appends the spawn entities to <new>.d3dbsp.ents and sets the clip map's numEntityChars."""
    ents = os.path.join(source, 'maps', 'mp', new + '.d3dbsp.ents')
    clip = os.path.join(source, 'clipmap', 'maps', 'mp', new + '.d3dbsp.json')
    for p in (ents, clip):
        if not os.path.isfile(p):
            raise SystemExit('%s is missing: is this a map dump?' % p)
    text = open(ents, 'rb').read()
    for classname, x, y, z, yaw in spawns:
        text += ('{\n%s "%s %s %s"\n%s "0 %s 0"\n%s "%s"\n}\n' % (
            keys['origin'], num(x), num(y), num(z), keys['angles'], num(yaw), keys['classname'], classname)).encode()
    open(ents, 'wb').write(text)
    data = open(clip, 'rb').read()
    found = re.findall(rb'"numEntityChars": \d+', data)
    if len(found) != 1:
        raise SystemExit('%s: numEntityChars not found once' % clip)
    data = data.replace(found[0], b'"numEntityChars": %d' % (len(text) + 1))  # the text and its NUL
    open(clip, 'wb').write(data)
    return len(text) + 1


def write_png(path, width, height, rgb):
    """A one-colour PNG (standard library)."""
    row = b'\0' + bytes(rgb) * width
    raw = zlib.compress(row * height, 9)

    def chunk(kind, body):
        return struct.pack('>I', len(body)) + kind + body + struct.pack('>I', zlib.crc32(kind + body) & 0xFFFFFFFF)
    with open(path, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0))
                + chunk(b'IDAT', raw) + chunk(b'IEND', b''))


def exe(oat, name):
    for n in (name + '.exe', name):
        if os.path.isfile(os.path.join(oat, n)):
            return os.path.join(oat, n)
    raise SystemExit('%s not found in %s' % (name, oat))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--dump')
    p.add_argument('--old')
    p.add_argument('--new')
    p.add_argument('--oat')
    p.add_argument('--load', action='append', default=[])
    p.add_argument('--out')
    p.add_argument('--title')
    p.add_argument('--description', default='')
    p.add_argument('--modes')
    p.add_argument('--images')
    p.add_argument('--spawns')
    p.add_argument('--teams', help='allies,axis character sets written to map.arena, for example sas_urban,opforce_henchmen')
    p.add_argument('--keys', default='classname=708,origin=709,angles=717')
    p.add_argument('--self-test', action='store_true')
    a = p.parse_args(argv)
    if a.self_test:
        return self_test()
    for k in ('dump', 'old', 'new', 'oat', 'out'):
        if not getattr(a, k):
            p.error('--%s is needed' % k)
    if not a.load:
        p.error('give --load <common_mp.ff> (from your own console)')
    if not re.fullmatch(r'mp_[a-z0-9_]+', a.new):
        raise SystemExit('the new name must look like mp_<lowercase letters, digits, _>')
    if os.path.exists(a.out):
        raise SystemExit('%s exists; give a new --out folder' % a.out)
    keys = dict(kv.split('=', 1) for kv in a.keys.split(','))
    linker, packager, unlinker = exe(a.oat, 'Linker'), exe(a.oat, 'MapPackager'), exe(a.oat, 'Unlinker')
    src = os.path.join(a.out, 'src')
    print('copied %d files' % copy_renamed(a.dump, src, a.old, a.new))
    if a.spawns:
        spawns = read_spawns(a.spawns)
        print('added %d spawn points; numEntityChars %d' % (len(spawns), add_spawns(src, a.new, spawns, keys)))
    linked = os.path.join(a.out, 'linked')
    os.makedirs(linked)
    args = [linker, '--base-folder', src, '--asset-search-path', src, '--source-search-path',
            os.path.join(src, 'zone_source'), '--output-folder', linked]
    for z in a.load:
        args += ['-l', os.path.abspath(z)]
    run(args + [a.new], os.path.join(a.out, 'link.log'))
    pin = os.path.join(a.out, 'package-in', a.new)
    os.makedirs(pin)
    shutil.copyfile(os.path.join(linked, a.new + '.ff'), os.path.join(pin, a.new + '.ff'))
    images = 0
    if a.images:
        for name in os.listdir(a.images):
            if name.lower().endswith(('.png', '.dds')):
                shutil.copyfile(os.path.join(a.images, name), os.path.join(pin, name.replace(a.old, a.new)))
                images += 1
    if not images:
        write_png(os.path.join(pin, 'loadscreen_%s.png' % a.new), *LOADSCREEN_SIZE, (40, 44, 52))
    title = (a.title or a.new).replace('"', "'")
    lines = ['    "name": "%s"' % title, '    "description": "%s"' % a.description.replace('"', "'")]
    if a.modes:
        lines.append('    "modes": "%s"' % a.modes)
    with open(os.path.join(pin, 'map.json'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('{\n' + ',\n'.join(lines) + '\n}\n')
    pout = os.path.join(a.out, 'package', a.new)
    run([packager, pin, '--output', pout], os.path.join(a.out, 'package.log'))
    problems = []
    for suffix in ('', '_load', '_preview'):
        zone = os.path.join(pout, a.new + suffix + '.ff')
        if not os.path.isfile(zone):
            problems.append('missing ' + zone)
            continue
        listing = run([unlinker, '--list', zone], os.path.join(a.out, 'list%s.log' % suffix))
        assets = [x for x in listing.splitlines() if ', ' in x and not x.startswith(('Loaded', 'Unloaded'))]
        if any(a.old in x for x in assets):
            problems.append('%s still names %s' % (os.path.basename(zone), a.old))
        if not any(a.new in x for x in assets):
            problems.append('%s does not name %s' % (os.path.basename(zone), a.new))
    if problems:
        raise SystemExit('check failed: ' + '; '.join(problems))
    console = os.path.join(a.out, 'usermaps', a.new)
    os.makedirs(console)
    for name in (a.new + '.ff', a.new + '_load.ff', a.new + '_preview.ff', 'map.arena', a.new + '.modes'):
        shutil.copyfile(os.path.join(pout, name), os.path.join(console, name))
    if a.teams:
        allies, axis = [t.strip() for t in a.teams.split(',')]
        arena = os.path.join(console, 'map.arena')
        text = open(arena, 'rb').read()
        m = re.search(rb'gametype[^\r\n]*', text)
        if m:
            eol = b'\r\n' if b'\r\n' in text else b'\n'
            add = eol + b'\tallieschar "%s"' % allies.encode() + eol + b'\taxischar "%s"' % axis.encode()
            open(arena, 'wb').write(text[:m.end()] + add + text[m.end():])
    print('checked: every zone names %s, none names %s' % (a.new, a.old))
    print('console folder: %s' % console)


def self_test():
    with tempfile.TemporaryDirectory() as d:
        dump = os.path.join(d, 'dump')
        for rel, data in {
            'zone_source/mp_oldroom.zone': b'>game,IW5Xenon\nclipmap_pvs,maps/mp/mp_oldroom.d3dbsp\n',
            'maps/mp/mp_oldroom.d3dbsp.ents': b'{\n708 "worldspawn"\n}\n{\n709 "0 0 64"\n708 "mp_dm_spawn"\n}\n',
            'clipmap/maps/mp/mp_oldroom.d3dbsp.json': b'{\n    "name": "maps/mp/mp_oldroom.d3dbsp",\n'
                                                       b'    "numEntityChars": 54,\n    "x": 1\n}\n',
            'maps/mp/mp_oldroom.gscbin': b'maps/mp/mp_oldroom\0\x01\x02compiled',
            'images/floor.iwi': b'\x00\x01binary image',
        }.items():
            path = os.path.join(dump, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            open(path, 'wb').write(data)
        src = os.path.join(d, 'src')
        assert copy_renamed(dump, src, 'mp_oldroom', 'mp_newroom') == 5
        assert open(os.path.join(src, 'zone_source', 'mp_newroom.zone'), 'rb').read().count(b'mp_newroom') == 1
        assert open(os.path.join(src, 'maps', 'mp', 'mp_newroom.gscbin'), 'rb').read() == \
            b'maps/mp/mp_newroom\0\x01\x02compiled'
        csv = os.path.join(d, 'spawns.csv')
        open(csv, 'w').write('# test\nmp_tdm_spawn_allies_start,-160,-64,16,90\nmp_dm_spawn,1.5,2,16,0\n')
        n = add_spawns(src, 'mp_newroom', read_spawns(csv), {'classname': '708', 'origin': '709', 'angles': '717'})
        ents = open(os.path.join(src, 'maps', 'mp', 'mp_newroom.d3dbsp.ents'), 'rb').read()
        assert n == len(ents) + 1
        assert b'709 "-160 -64 16"\n717 "0 90 0"\n708 "mp_tdm_spawn_allies_start"' in ents
        assert b'709 "1.5 2 16"' in ents
        clip = open(os.path.join(src, 'clipmap', 'maps', 'mp', 'mp_newroom.d3dbsp.json'), 'rb').read()
        assert b'"numEntityChars": %d,' % n in clip and b'mp_newroom' in clip
        open(os.path.join(dump, 'images', 'bad.bin'), 'wb').write(b'\x00mp_oldroom\x00')
        try:
            copy_renamed(dump, os.path.join(d, 'src2'), 'mp_oldroom', 'mp_newroom')
            raise AssertionError('a binary file with the old name must stop the copy')
        except SystemExit:
            pass
        png = os.path.join(d, 'l.png')
        write_png(png, 4, 3, (1, 2, 3))
        data = open(png, 'rb').read()
        assert data[:8] == b'\x89PNG\r\n\x1a\n' and struct.unpack('>II', data[16:24]) == (4, 3)
        try:
            from PIL import Image  # optional: decode the PNG when Pillow is there
            assert Image.open(png).convert('RGB').getpixel((3, 2)) == (1, 2, 3)
        except ImportError:
            pass
    print('clone_map self-test passed: names replaced, script header renamed, spawns added, numEntityChars set, '
          'binary name refused, PNG written')


if __name__ == '__main__':
    sys.exit(main())
