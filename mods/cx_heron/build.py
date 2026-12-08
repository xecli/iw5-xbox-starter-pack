r"""cx_heron: the stock L96A1 becomes the "S1 Heron", an original sniper rifle with lights. CodXe IW5 base mod.

    python build.py --oat <OpenAssetTools folder> --dump <unpacked common_mp folder> --zones <zone folder>
                    [--from-blend | --generate [--repaint] [--save-model]] [--blender <blender.exe>]
                    [--texconv <texconv.exe>] [--xma2encode <xma2encode.exe>] [--out <folder>]

  --oat         the folder of OpenAssetTools for IW5 Xbox (Linker.exe, Unlinker.exe, XenonImageConverter.exe)
  --dump        the stock zone common_mp unpacked with that Unlinker (`Unlinker.exe -o <folder> common_mp.ff`, then the
                folder that holds weapons/, xmodel/, model_export/, materials/, attachment/, fx/, tracer/,
                soundaliases/, images/)
  --zones       a folder with code_post_gfx_mp.ff and common_mp.ff copied from your own console (the Linker loads them)
  Where the model comes from (default: source/model/*.glb as committed; no Blender needed):
  --from-blend  export the models from source/model/cx_heron.blend first (after you edited it in Blender)
  --generate    make the models again with source/blender_make_heron.py, the way they were first made
  --repaint     (with --generate) paint the textures again with source/paint_heron.py
  --save-model  (with --generate) write the result to source/model: cx_heron.blend, the .glb files, the textures
  --blender     Blender 4.5, for --from-blend and --generate (default: blender on the PATH)
  --texconv     DirectXTex texconv (default: texconv on the PATH)
  --xma2encode  the XMA encoder of the Xbox 360 SDK (not included, not a public download). Only needed after you
                replace source/sounds/rail.wav: without it source/sounds/rail.xma is used
  --out         where the build goes (default: a folder "build" next to this file). An older build in it is moved
                to <out>/_aside, never deleted

It builds cx_heron and the fallback cx_heron_b (stock scope picture), verifies both (<out>/<mod>/verify.txt), draws
the camo contact sheet (<out>/camo/camo_sheet.png: the default look and every stock camo on the Heron beside the
stock L96A1, shader maths of source/camo_preview.py) and writes <out>/console/mods/<mod>/mod.ff. Copy
<out>/console/mods/cx_heron to _codxe\games\iw5\mods\cx_heron on the console. cx_heron_b is a fallback for builders
and is not in the zip.

What the mod replaces, all by name, all only the L96A1's:
  weapon iw5_l96a1_mp          the stock file with the plain view/world model slots set to the Heron and the 13 camo
                               slots (gunModel2..14, worldModel2..14) to the Heron in that camo, tracerType cx_heron,
                               the two muzzle flashes ours; stats, anims, attachments and their overrides untouched but
                               one line: the silencer's player sound (see README.md)
  attachment acog, thermal, silencer03, xmags, heartbeat   unchanged copies of the stock files (the Linker needs them)
  xmodel viewmodel_l96a1_scope_iw5, weapon_l96a1_scope_iw5
                               the L96's scope attachment models (used by the default scope and the variable zoom
                               scope) -> the Heron's scope, so ACOG and thermal still take its place
  sound weap_l96a1_fire_plr    the player's fire alias -> the loaded sound cx_heron/rail
  localize WEAPON_L96A1        "S1 Heron" (only iw5_l96a1_mp uses this string)
  attachment l96a1scope, l96a1scopevz   (cx_heron only, not cx_heron_b) the stock files with the scope picture set to
                               our material cx_heron_scope_overlay: other rifles keep the stock picture
and adds: xmodels viewmodel_cx_heron / weapon_cx_heron (the rifle without its scope) and their 13 camo forms
viewmodel_cx_heron_<camo> / weapon_cx_heron_<camo>, materials mq/mtl_cx_heron (lit), mq/mtl_cx_heron_<camo> and
mq/mtl_cx_heron_glow (unlit: the lights), their images, tracer cx_heron, effects cx_heron/flash_view and
cx_heron/flash_world, the scope picture materials.

Sources (source/): model/ (the editable model: cx_heron.blend, a .glb of each part, textures/*.png),
blender_make_heron.py (how the model was made, in Blender from boxes and cylinders on the L96's skeleton),
paint_heron.py (how the textures were painted), camo_preview.py (the offline camo check), sounds/rail.wav
(synthesised) and rail.xma (rail.wav encoded). Everything is original work.

Pack tools used: tools/zone/link_mod.py (three links: own files from disk, stock assets as references) and
tools/sound/make_sound.py (the alias list header and the falloff curve).
"""
import argparse
import csv
import hashlib
import io
import json
import os
import shutil
import struct
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__)).replace('\\', '/')
SRC = f'{ROOT}/source'
TOOLS = os.path.normpath(f'{ROOT}/../../tools').replace('\\', '/')   # the pack's tools/ (mods/cx_heron or source/cx_heron)
sys.path.insert(0, SRC)
sys.path.insert(0, f'{TOOLS}/sound')
import check_model as chk  # noqa: E402
import make_sound  # noqa: E402

# Set by main() from the command line (see the docstring).
CM = OAT = BLENDER = TEXCONV = CONV = XMA2ENCODE = ZONES = OUT = MODE = TEXDIR = None
MODEL = f'{SRC}/model'   # the editable model: cx_heron.blend, the .glb of each part, textures/

WEAPON = 'iw5_l96a1_mp'
MAT, GLOW = 'mq/mtl_cx_heron', 'mq/mtl_cx_heron_glow'
MAT_DONOR, GLOW_DONOR = 'mq/mtl_weapon_l_96_a1', 'mq/mtl_weapon_thermal_screen'
# The Heron's materials are the stock L96A1 materials (the base one and its 13 camo forms) with the L96A1's own
# images replaced by the Heron's. Base material: the flat paint image detail_black_paint_b instead of the L96A1's
# khaki, which gives the default black/gunmetal look (see source/paint_heron.py). Every other image of those
# materials (the camo patterns, the gold camo's grey and gold specular) is the stock one, by reference.
RENAME = {'weapon_l_96_a1_col': 'cx_heron_col', 'weapon_l_96_a1_nml': 'cx_heron_nml',
          '~weapon_l_96_a1_spc-rgb&weapo~8180928d': 'cx_heron_spc', 'weapon_l_96_a1_cos': 'cx_heron_cos',
          'detail_kaki_paint_02': 'detail_black_paint_b'}
#          new model               skeleton donor            root bone     part     scope gun
MODELS = [('viewmodel_cx_heron', 'viewmodel_l96a1_iw5', 'j_gun', 'body', None),
          ('weapon_cx_heron', 'weapon_l96a1_iw5', 'tag_weapon', 'body', None),
          ('viewmodel_l96a1_scope_iw5', 'viewmodel_l96a1_scope_iw5', 'tag_scope', 'scope', 'view'),
          ('weapon_l96a1_scope_iw5', 'weapon_l96a1_scope_iw5', 'tag_scope', 'scope', 'world')]
#         image               semantic format      size
IMAGES = {'cx_heron_col': (2, 'BC3_UNORM', 1024, 0), 'cx_heron_nml': (5, 'BC5_UNORM', 512, 0),
          'cx_heron_spc': (8, 'BC3_UNORM', 512, 0), 'cx_heron_cos': (3, 'BC1_UNORM', 512, 0),
          'cx_heron_glow_col': (2, 'BC1_UNORM', 64, 0),
          'cx_heron_scope_720': (0, 'BC3_UNORM', 720, 1), 'cx_heron_scope_360': (0, 'BC3_UNORM', 360, 1)}
TRACER, FLASH_V, FLASH_W = 'cx_heron', 'cx_heron/flash_view', 'cx_heron/flash_world'
SOUND, CURVE = 'cx_heron/rail', 'cx_heron_curve'
CURVE_POINTS = [(0.0, 1.0), (0.5, 0.75), (1.0, 0.0)]   # full volume near, 3/4 at half the distance, silent at the end
OVERLAY = {'scope_overlay_us_iw5': ('cx_heron_scope_overlay', 'cx_heron_scope_720'),
           'scope_overlay_us_iw5_low_res': ('cx_heron_scope_overlay_low_res', 'cx_heron_scope_360')}
SCOPES = ['l96a1scope', 'l96a1scopevz']
HOT = [(1.0, 0.10, 0.04), (1.0, 0.16, 0.05), (1.0, 0.45, 0.20), (1.0, 0.16, 0.05), (1.0, 0.06, 0.03)]
BS = chr(92)
MISSING_ALIAS, PRESENT_ALIAS = 'weap_snipersilenced_fire_plr', 'weap_snipersilenced_fire_npc'


# ------------------------------------------------------------------ small helpers
def run(args, cwd=None, check=True):
    """runs a tool without a console window; returns its output, stops the build when it fails"""
    r = subprocess.run(args, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace',
                       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    if check and r.returncode:
        print(r.stdout)
        raise SystemExit(f'failed ({r.returncode}): {" ".join(args)}')
    return r.stdout


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w', newline='\n', encoding='utf8').write(text)


def fresh(path):
    """an empty folder at path; an older one is moved to <its parent>/_aside/<name>-NN (never deleted)"""
    if os.path.exists(path):
        aside = os.path.join(os.path.dirname(path), '_aside')
        os.makedirs(aside, exist_ok=True)
        n = 1
        while os.path.exists(os.path.join(aside, f'{os.path.basename(path)}-{n:02d}')):
            n += 1
        shutil.move(path, os.path.join(aside, f'{os.path.basename(path)}-{n:02d}'))
    os.makedirs(path)


def str_file(path, strings):
    """a localized string file (.str) as the game's string editor writes it"""
    lines = ['VERSION             "1"', 'CONFIG              "C:/trees/cod3/cod3/bin/StringEd.cfg"',
             'FILENOTES           ""', '']
    for k, v in strings.items():
        lines += [f'REFERENCE           {k}', f'LANG_ENGLISH        "{v}"', '']
    lines.append('ENDMARKER')
    write(path, '\n'.join(lines) + '\n')


def encode_xma(wav, dst):
    """the sound as XMA: encoded from the .wav with --xma2encode, else the ready rail.xma next to it"""
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if XMA2ENCODE:
        run([XMA2ENCODE, wav.replace('/', '\\'), '/TargetFile', dst.replace('/', '\\'), '/Quality', '60',
             '/BlockSize', '2'])
        if not os.path.isfile(dst):
            raise SystemExit(f'xma2encode wrote nothing: {dst}')
    else:
        shutil.copyfile(os.path.splitext(wav)[0] + '.xma', dst)
    return os.path.getsize(dst)


def loaded_flags(stock_flags_hex):
    """stock alias flags with the load type set to loaded (0x80) instead of streamed (0x100)"""
    f = int(stock_flags_hex, 16)
    return f'0x{(f & ~0x180) | 0x80:08x}'


def dds_info(path):
    h = open(path, 'rb').read(128)
    if h[:4] != b'DDS ':
        raise SystemExit(f'{path}: not a DDS')
    height, width = struct.unpack_from('<II', h, 12)
    return {'w': width, 'h': height, 'mips': max(1, struct.unpack_from('<I', h, 28)[0]), 'fourcc': h[84:88]}


def sha256(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()


def link_mod(work, console, mod_dir):
    """tools/zone/link_mod.py: link the mod folder (zone.txt + assets/) with the two stock zones loaded; every stock
    asset the mod uses becomes a reference. Returns (mod.ff, the link output plus the assets the final link still
    copied from a stock zone, one 'copied:' line each)"""
    out = run([sys.executable, f'{TOOLS}/zone/link_mod.py', '--oat', OAT, '--mod', mod_dir,
               '--load', f'{ZONES}/code_post_gfx_mp.ff', '--load', f'{ZONES}/common_mp.ff',
               '--out', console, '--build', work], check=False)
    ff = f'{console}/mod.ff'
    log = f'{work}/linker1.log'
    if not os.path.isfile(ff) or not os.path.isfile(log):
        print(out)
        raise SystemExit(f'link failed (see {work})')
    out += ''.join(f'  copied: {l.strip()}\n' for l in open(log, encoding='utf8', errors='replace')
                   if '(src: ' in l and '(src: disk)' not in l)
    write(f'{work}/link.out.txt', out)
    print(out)
    return ff, out


def listing(ff):
    return run([f'{OAT}/Unlinker.exe', '--list', ff])


def unlink(ff, dst):
    run([f'{OAT}/Unlinker.exe', '-o', dst, ff])
    return dst


def fields(path):
    t = open(path, encoding='latin1').read().split(BS)
    return t, dict(zip(t[1::2], t[2::2]))


def set_field(t, key, value):
    idx = [i for i in range(1, len(t) - 1, 2) if t[i] == key]
    if len(idx) != 1:
        raise SystemExit(f'weapon field {key}: {len(idx)} matches')
    t[idx[0] + 1] = value


def glb_rename_material(src, dst, rename):
    """copies a .glb with its materials renamed (mesh, skin and bones byte for byte)"""
    b = open(src, 'rb').read()
    n = struct.unpack_from('<I', b, 12)[0]
    j = json.loads(b[20:20 + n])
    rest = b[20 + n:]
    for m in j.get('materials', []):
        m['name'] = rename.get(m['name'], m['name'])
    js = json.dumps(j, separators=(',', ':')).encode()
    js += b' ' * (-len(js) % 4)
    open(dst, 'wb').write(b'glTF' + struct.pack('<II', 2, 12 + 8 + len(js) + len(rest))
                          + struct.pack('<I4s', len(js), b'JSON') + js + rest)


def glb(path):
    b = open(path, 'rb').read()
    n = struct.unpack_from('<I', b, 12)[0]
    return json.loads(b[20:20 + n]), b[20 + n + 8:]


def positions(path):
    """every vertex position of a glb (all primitives), glTF space"""
    import numpy as np
    j, bin_ = glb(path)
    out = []
    for me in j['meshes']:
        for p in me['primitives']:
            a = j['accessors'][p['attributes']['POSITION']]
            v = j['bufferViews'][a['bufferView']]
            off, stride = v.get('byteOffset', 0) + a.get('byteOffset', 0), v.get('byteStride') or 12
            idx = j['accessors'][p['indices']]
            iv = j['bufferViews'][idx['bufferView']]
            fmt = {5121: 'B', 5123: 'H', 5125: 'I'}[idx['componentType']]
            used = sorted(set(struct.unpack_from(f'<{idx["count"]}{fmt}', bin_,
                                                 iv.get('byteOffset', 0) + idx.get('byteOffset', 0))))
            out += [struct.unpack_from('<3f', bin_, off + i * stride) for i in used]
    return np.array(out)


def bone_pos(path, name):
    """a bone's position in the model's glTF space (from the inverse bind matrices)"""
    import numpy as np
    j, bin_ = glb(path)
    sk = j['skins'][0]
    names = [j['nodes'][i]['name'] for i in sk['joints']]
    a = j['accessors'][sk['inverseBindMatrices']]
    v = j['bufferViews'][a['bufferView']]
    m = np.frombuffer(bin_, '<f4', 16, v.get('byteOffset', 0) + a.get('byteOffset', 0) + 64 * names.index(name))
    return np.linalg.inv(m.reshape(4, 4).T)[:3, 3]


def tint(j, grow=1.8):
    """a stock muzzle flash turned red: sprite and light colours (brightness kept), smoke and distortion left; the
    glow sprite larger"""
    changed = grown = 0
    for e in j['oneShot'] + j['looping'] + j['emission']:
        mats = ' '.join(v if isinstance(v, str) else json.dumps(v) for v in (e.get('visuals') or []))
        if not e.get('visSamples') or 'distortion' in mats or 'smk' in mats:
            continue
        k = (1.0, 0.30, 0.16) if e.get('type') == 'omni_light' else (1.0, 0.14, 0.07)
        for s in e['visSamples']:
            for half in ('base', 'amplitude'):
                a, r, g, b = s[half]['color']
                lum = max(r, g, b)
                s[half]['color'] = [a] + [int(min(255, round(lum * x))) for x in k]
                if mats == 'gfx_glow_org':
                    s[half]['size'] = [v * grow for v in s[half]['size']]
        changed += 1
        grown += mats == 'gfx_glow_org'
    return changed, grown


def colours(j):
    return [s[h]['color'] for part in ('looping', 'oneShot', 'emission') for e in j.get(part, [])
            for s in (e.get('visSamples') or []) for h in ('base', 'amplitude')]


WHOLE = [MODELS[0][0], MODELS[1][0]]   # the whole rifles (body and scope in one model): checks and pictures only


def check_models(bd):
    """skeleton and normals of the four linked models. Returns verify lines and problems"""
    lines, bad = [], []
    for new, donor, root, part, gun in MODELS:
        out_glb = f'{bd}/blender/{new}_lod0.glb'
        r = subprocess.run([sys.executable, '-I', f'{SRC}/compare_skel.py', f'{CM}/model_export/{donor}_lod0.glb',
                            out_glb], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        lines.append(f'  {new} ({MODE} model): {r.stdout.strip().splitlines()[-1]}')
        if r.returncode:
            bad.append(f'{new} skeleton')
        n, good, worst = chk.outward(out_glb)
        lines.append(f'  {new} ({MODE} model): {good} of {n} parts with every normal outward {worst}')
        if n != good:
            bad.append(f'{new} normals')
    return lines, bad


def models_from_repo(bd):
    """the models as committed in source/model (no Blender needed)"""
    for d in ('blender', 'whole'):
        os.makedirs(f'{bd}/{d}', exist_ok=True)
    for new, *_ in MODELS:
        shutil.copyfile(f'{MODEL}/{new}_lod0.glb', f'{bd}/blender/{new}_lod0.glb')
    for new in WHOLE:
        shutil.copyfile(f'{MODEL}/{new}_whole_lod0.glb', f'{bd}/whole/{new}_lod0.glb')
    return [f'models: source/model/*.glb as committed'], []


def models_from_blend(bd):
    """the models exported from source/model/cx_heron.blend (after you edited it in Blender)"""
    names = [m[0] for m in MODELS] + [f'{n}_whole' for n in WHOLE]
    out = run([BLENDER, '-b', f'{MODEL}/cx_heron.blend', '--python', f'{SRC}/blender_export_heron.py', '--',
               f'{bd}/export'] + names)
    write(f'{bd}/export.log', out)
    for d in ('blender', 'whole'):
        os.makedirs(f'{bd}/{d}', exist_ok=True)
    for new, *_ in MODELS:
        shutil.copyfile(f'{bd}/export/{new}_lod0.glb', f'{bd}/blender/{new}_lod0.glb')
    for new in WHOLE:
        shutil.copyfile(f'{bd}/export/{new}_whole_lod0.glb', f'{bd}/whole/{new}_lod0.glb')
    return [l for l in out.splitlines() if l.startswith('CXHERON')], []


def models_generated(bd):
    """the models made again from blender_make_heron.py (the way they were first made), plus the triangle list the
    textures are painted from (bd/tris.json)"""
    lines = []
    os.makedirs(f'{bd}/blender', exist_ok=True)
    tag = {}
    for kind, donor in (('view', 'viewmodel_l96a1_iw5'), ('world', 'weapon_l96a1_iw5')):
        g = f'{CM}/model_export/{donor}_lod0.glb'
        d = bone_pos(g, 'tag_scope') - bone_pos(g, 'tag_flash')
        # glTF space: x forward along the bore, y up; gun frame: u = x - (tag_flash.x - 38), w = y - tag_flash.y
        tag[kind] = (float(d[0]) + 38.0, float(d[1]))
    lines.append(f'tag_scope in the gun frame (u, w): view {tag["view"][0]:.2f}, {tag["view"][1]:.2f}; world '
                 f'{tag["world"][0]:.2f}, {tag["world"][1]:.2f}')
    os.makedirs(f'{bd}/blend', exist_ok=True)
    for new, donor, root, part, gun in MODELS:
        out_glb = f'{bd}/blender/{new}_lod0.glb'
        args = [BLENDER, '-b', '--factory-startup', '--python', f'{SRC}/blender_make_heron.py', '--',
                f'{CM}/model_export/{donor}_lod0.glb', root, out_glb, f'{bd}/blend/{new}_lod0.blend', MAT, '-', GLOW,
                part]
        if gun:
            args.append(f'{gun},{tag[gun][0]:.4f},{tag[gun][1]:.4f}')
        out = run(args)
        write(f'{bd}/blender/{new}.log', out)
        lines += [l for l in out.splitlines() if l.startswith('CXSNIPER') and ('mesh' in l or 'decorations' in l)]
    os.makedirs(f'{bd}/whole', exist_ok=True)
    for new, donor, root, _, _ in MODELS[:2]:
        out = run([BLENDER, '-b', '--factory-startup', '--python', f'{SRC}/blender_make_heron.py', '--',
                   f'{CM}/model_export/{donor}_lod0.glb', root, f'{bd}/whole/{new}_lod0.glb',
                   f'{bd}/blend/{new}_whole_lod0.blend', MAT, f'{bd}/tris.json' if root == 'j_gun' else '-', GLOW,
                   'all'])
        write(f'{bd}/whole/{new}.log', out)
    return lines, []


def images(bd):
    lines, bad = [], []
    os.makedirs(f'{bd}/images', exist_ok=True)
    for name, (sem, fmt, size, two_d) in IMAGES.items():
        png = f'{TEXDIR}/{name}.png'
        work = f'{bd}/images'
        shutil.copyfile(png, f'{work}/{name}.png')
        run([TEXCONV, '-nologo', '-y', '-f', fmt, '-m', '1' if two_d else '0', '-dx9', '-sepalpha', '-o', work,
                f'{work}/{name}.png'])
        levels = chk.mips(f'{work}/{name}.dds')
        good = chk.mips_ok(levels)
        out = run([CONV, '--semantic', str(sem), f'{name}.dds'], cwd=work)
        lines.append(f'image {name}: {out.strip().splitlines()[-1]}; mip levels '
                     f'{"all like level 0" if good else "A LEVEL DIFFERS"}')
        if not good:
            bad.append(name)
    return lines, bad


def build(mod, full, shared, pre_lines, pre_bad):
    bd = f'{OUT}/{mod}'
    item, aa = f'{bd}/item', f'{bd}/item/mod/assets'
    lines, bad = list(pre_lines), list(pre_bad)
    for d in ('model_export', 'xmodel', 'images', 'weapons', 'tracer', 'soundaliases'):
        os.makedirs(f'{aa}/{d}', exist_ok=True)
    # models
    for new, donor, root, part, gun in MODELS:
        shutil.copyfile(f'{shared}/blender/{new}_lod0.glb', f'{aa}/model_export/{new}_lod0.glb')
        m = json.load(open(f'{CM}/xmodel/{donor}.json', encoding='utf8'))
        m['lods'] = [{'distance': m['lods'][-1]['distance'], 'file': f'model_export/{new}_lod0.glb'}]
        if 'collLod' in m:
            m['collLod'] = 0
        write(f'{aa}/xmodel/{new}.json', json.dumps(m, indent=4) + '\n')
    # images and materials
    use = [n for n in IMAGES if full or 'scope' not in n]
    for n in use:
        shutil.copyfile(f'{shared}/images/{n}.xbox360.img', f'{aa}/images/{n}.xbox360.img')
    stock_refs = []

    def heron_material(stock, name):
        j = json.load(open(f'{CM}/materials/{stock}.json', encoding='utf8'))
        for t in j['textures']:
            t['image'] = RENAME.get(t['image'], t['image'])
            if not t['image'].startswith('cx_heron') and f'image,,{t["image"]}' not in stock_refs:
                stock_refs.append(f'image,,{t["image"]}')
        write(f'{aa}/materials/{name}.json', json.dumps(j, indent=4) + '\n')
        return j
    m = heron_material(MAT_DONOR, MAT)
    # Camo forms. The stock weapon's gunModel2..14 / worldModel2..14 are the L96A1 in each Create a Class camo
    # (viewmodel_l96a1_iw5_<camo>, material mq/mtl_weapon_l_96_a1_<camo>); the Heron gets the same slots with
    # viewmodel_cx_heron_<camo> / weapon_cx_heron_<camo>, material mq/mtl_cx_heron_<camo>.
    wd0 = fields(f'{CM}/weapons/{WEAPON}')[1]
    camos = [wd0[f'gunModel{n}'][len(MODELS[0][1]) + 1:] for n in range(2, 17) if wd0.get(f'gunModel{n}')]
    for c in camos:
        heron_material(f'{MAT_DONOR}_{c}', f'{MAT}_{c}')
    g = json.load(open(f'{CM}/materials/{GLOW_DONOR}.json', encoding='utf8'))
    g['textures'][0]['image'] = 'cx_heron_glow_col'
    write(f'{aa}/materials/{GLOW}.json', json.dumps(g, indent=4) + '\n')
    zone = [f'techniqueset,,{m["techniqueSet"]}', f'techniqueset,,{g["techniqueSet"]}'] + stock_refs \
        + [f'material,{MAT}', f'material,{GLOW}'] + [f'material,{MAT}_{c}' for c in camos]
    # Camo models: the body models with the material renamed (same mesh, skin and bones; OAT stores equal vertex
    # and index buffers once).
    camo_models = {}
    for new, *_ in MODELS[:2]:
        base = json.load(open(f'{aa}/xmodel/{new}.json', encoding='utf8'))
        for c in camos:
            name = f'{new}_{c}'
            glb_rename_material(f'{aa}/model_export/{new}_lod0.glb', f'{aa}/model_export/{name}_lod0.glb',
                                {MAT: f'{MAT}_{c}'})
            cj = dict(base)
            cj['lods'] = [dict(base['lods'][0], file=f'model_export/{name}_lod0.glb')]
            write(f'{aa}/xmodel/{name}.json', json.dumps(cj, indent=4) + '\n')
            camo_models[(new, c)] = name
    if full:
        zone.append('techniqueset,,2d')
        for stock, (new, img) in OVERLAY.items():
            o = json.load(open(f'{CM}/materials/{stock}.json', encoding='utf8'))
            o['textures'][0]['image'] = img
            write(f'{aa}/materials/{new}.json', json.dumps(o, indent=4) + '\n')
            zone.append(f'material,{new}')
    # Every attachment the weapon names has to be in the zone as a file: the Linker sorts a weapon's attachments into
    # scope / under-barrel / other slots by reading them, and counts one it only has by reference as a scope
    # ("Cannot have more than 6 scopes"). The shared ones (acog, thermal, silencer03, xmags, heartbeat) are the stock
    # files unchanged; only the two L96 scopes get our scope picture, and only in the full variant.
    attach = fields(f'{CM}/weapons/{WEAPON}')[1]['attachments'].split()
    for a in attach:
        j = json.load(open(f'{CM}/attachment/{a}.json', encoding='utf8'))
        if full and a in SCOPES:
            for k, v in j['adsOverlay'].items():
                if v in OVERLAY:
                    j['adsOverlay'][k] = OVERLAY[v][0]
        write(f'{aa}/attachment/{a}.json', json.dumps(j, indent=4) + '\n')
    zone += [f'xmodel,{x[0]}' for x in MODELS] + [f'xmodel,{n}' for n in camo_models.values()]
    # tracer: the stock sniper tracer at a size that shows (width 40, length 600, every shot), red with a hot core
    t = open(f'{CM}/tracer/sniper', encoding='latin1').read().split(BS)
    keys, td = t[1::2], dict(zip(t[1::2], t[2::2]))
    td.update(drawInterval='1', beamWidth='40', beamLength='600')
    for i, c in enumerate(HOT):
        for ch, v in zip('RGBA', c + (1.0,)):
            td[f'color{ch}{i}'] = f'{v:g}'
    write(f'{aa}/tracer/{TRACER}', t[0] + ''.join(BS + k + BS + td[k] for k in keys))
    zone.append(f'tracer,{TRACER}')
    # weapon
    wt, wd = fields(f'{CM}/weapons/{WEAPON}')
    fx = {}
    for new, key in ((FLASH_V, 'viewFlashEffect'), (FLASH_W, 'worldFlashEffect')):
        j = json.load(open(f'{CM}/fx/{wd[key]}.json', encoding='utf8'))
        changed, grown = tint(j)
        fx[new] = (j, changed, grown, wd[key])
        write(f'{aa}/fx/{new}.json', json.dumps(j, indent=4) + '\n')
        zone.append(f'fx,{new}')
        set_field(wt, key, new)
    slots = 0
    want_slots = {}
    for n in [''] + [str(i) for i in range(2, 17)]:
        c = camos[int(n) - 2] if n and int(n) - 2 < len(camos) else None
        for k, v in ((f'gunModel{n}', MODELS[0][0]), (f'worldModel{n}', MODELS[1][0])):
            if wd.get(k):
                want_slots[k] = camo_models[(v, c)] if c else v
                set_field(wt, k, want_slots[k])
                slots += 1
    set_field(wt, 'tracerType', TRACER)
    # The stock file's silencer override for the player's shot names weap_snipersilenced_fire_plr, an alias no
    # multiplayer zone holds (only single-player zones do); the Linker cannot resolve it. The third-person silenced
    # alias exists in common_mp and is used in its place.
    so = wd['soundOverrides']
    if so.count(MISSING_ALIAS) != 1:
        raise SystemExit('soundOverrides: the silencer line changed')
    set_field(wt, 'soundOverrides', so.replace(MISSING_ALIAS, PRESENT_ALIAS))
    open(f'{aa}/weapons/{WEAPON}', 'w', encoding='latin1', newline='').write(BS.join(wt))
    # sound: the stock row of the L96's player fire alias, playing our loaded sound
    xma = encode_xma(f'{SRC}/sounds/rail.wav', f'{aa}/sound/{SOUND}.xma')
    write(f'{aa}/soundaliases/{CURVE}.vfcurve', make_sound.curve_text(CURVE_POINTS))
    alias = wd['fireSoundPlayer']
    rows = list(csv.reader(io.StringIO(open(f'{CM}/soundaliases/{alias}.csv', encoding='utf8').read())))
    row = dict(zip(rows[0], rows[1]))
    stock_flags = row['flags']
    row.update(file=SOUND, secondary='', chain='', subtitle='', sequence='0', flags=loaded_flags(row['flags']),
               volume_falloff_curve=CURVE, speaker_map='', file_group='', file_exists='')
    buf = io.StringIO()
    csv.writer(buf, lineterminator='').writerow([row[h] for h in make_sound.ALIAS_HEADER.split(',')])
    write(f'{aa}/soundaliases/{alias}.csv', make_sound.ALIAS_HEADER + '\n' + buf.getvalue() + '\n')
    zone += [f'soundcurve,{CURVE}', f'sound,{alias}']
    zone += [f'attachment,{a}' for a in attach]
    zone.append(f'weapon,{WEAPON}')
    str_file(f'{aa}/english/localizedstrings/mod.str', {wd['displayName']: 'S1 Heron'})
    zone.append(f'localize,{wd["displayName"]}')
    write(f'{item}/mod/zone.txt', '\n'.join(zone) + '\n')
    console = f'{OUT}/console/mods/{mod}'
    ff, out = link_mod(f'{bd}/link', console, f'{item}/mod')
    lst = listing(ff)
    un = unlink(ff, f'{bd}/unlinked')
    # ---------------------------------------------------------------- read back
    need = [f'weapon, {WEAPON}', f'material, {MAT}', f'material, {GLOW}', f'tracer, {TRACER}', f'fx, {FLASH_V}',
            f'fx, {FLASH_W}', f'sound, {alias}', f'loadedsound, {SOUND}', f'localize, {wd["displayName"]}'] \
        + [f'xmodel, {x[0]}' for x in MODELS] + [f'image, {n}' for n in use]
    need += [f'attachment, {a}' for a in attach]
    need += [f'material, {MAT}_{c}' for c in camos] + [f'xmodel, {n}' for n in camo_models.values()]
    if full:
        need += [f'material, {v[0]}' for v in OVERLAY.values()]
    for n in need:
        if n not in lst:
            lines.append(f'{n}: MISSING')
            bad.append(n)
    extra = [l.strip() for l in lst.splitlines() if l.strip().split(',')[0] in ('attachment', 'weapon', 'xmodel',
                                                                                'sound', 'material', 'image')
             and l.strip() not in need]
    refs = [l for l in extra if l.split(', ', 1)[1].startswith(',')]
    extra = [l for l in extra if l not in refs]
    lines.append(f'zone: {len(need)} named assets present; {len(refs)} stock assets named as references only (no data '
                 f'in the zone; they stay the stock ones); other weapons / models / attachments / sounds / materials / '
                 f'images with data in the zone: {extra if extra else "none"}')
    if extra:
        bad.append('stock assets copied into the zone')
    import numpy as np
    for new, donor, root, part, gun in MODELS:
        xm = f'{un}/xmodel/{new}.xbox360.xmodel'
        rec = open(xm, 'rb').read() if os.path.exists(xm) else b''
        mem = struct.unpack_from('>I', rec, 284)[0] if len(rec) > 288 else 0
        info = chk.surface_info(xm) if rec else []
        sf = f'{un}/xmodelsurfs/{new}_lod0.xbox360.xmodelsurfs'
        good = os.path.exists(sf) and chk.surfaces_ok(sf)
        r = subprocess.run([sys.executable, '-I', f'{SRC}/compare_skel.py', f'{CM}/model_export/{donor}_lod0.glb',
                            f'{un}/model_export/{new}_lod0.glb'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           text=True)
        lines.append(f'{new}: memUsage {mem}, surface info {info}, surfaces '
                     f'{"as stock (normals, tangents, winding)" if good else "NOT AS STOCK"}, skeleton against {donor}: '
                     f'{r.stdout.strip().splitlines()[-1]}')
        if not mem or not info or not all(v > 0 for v in info) or not good or r.returncode:
            bad.append(new)
    # body + scope (put back on the gun's tag_scope) = the whole rifle made in one piece by the same script
    for body, scope, donor, ref in ((MODELS[0][0], MODELS[2][0], MODELS[0][1], 'viewmodel_cx_heron'),
                                    (MODELS[1][0], MODELS[3][0], MODELS[1][1], 'weapon_cx_heron')):
        refp = f'{shared}/whole/{ref}_lod0.glb'
        ts = bone_pos(f'{CM}/model_export/{donor}_lod0.glb', 'tag_scope')
        got = np.vstack([positions(f'{un}/model_export/{body}_lod0.glb'),
                         positions(f'{un}/model_export/{scope}_lod0.glb') + ts])
        want = positions(refp)
        a = {tuple(x) for x in np.round(got, 2).tolist()}
        b = {tuple(x) for x in np.round(want, 2).tolist()}
        near = len(a ^ b)
        if near:   # rounding at a boundary: compare by distance
            from_b = np.array(sorted(b - a)) if b - a else np.zeros((0, 3))
            ga = np.array(sorted(a))
            far = sum(1 for p in from_b if np.abs(ga - p).max(1).min() > 0.02)
            from_a = np.array(sorted(a - b)) if a - b else np.zeros((0, 3))
            gb = np.array(sorted(b))
            far += sum(1 for p in from_a if np.abs(gb - p).max(1).min() > 0.02)
        else:
            far = 0
        lines.append(f'{body} + {scope} on tag_scope: {len(a)} distinct vertex positions, the whole rifle of the '
                     f'one-piece model {len(b)}; positions further than 0.02 from the other: {far}'
                     + ('' if MODE == 'generated' else ' (information only: the whole rifle is not rebuilt from an '
                                                       'edited model)'))
        if far and MODE == 'generated':
            bad.append(f'{body} assembly')
    # materials: each read back with the stock material's images, the L96A1's own ones replaced by the Heron's
    for name, stock in [(MAT, MAT_DONOR), (GLOW, None)] + [(f'{MAT}_{c}', f'{MAT_DONOR}_{c}') for c in camos]:
        p = f'{un}/materials/{name}.json'
        mm = json.load(open(p, encoding='utf8')) if os.path.exists(p) else {}
        got = [x['image'] for x in mm.get('textures', [])]
        if stock:
            sj = json.load(open(f'{CM}/materials/{stock}.json', encoding='utf8'))
            want = [RENAME.get(x['image'], x['image']) for x in sj['textures']]
            ok = got == want and mm.get('techniqueSet') == sj['techniqueSet'] and mm.get('constants') == sj['constants']
        else:
            ok = got == ['cx_heron_glow_col']
        if name in (MAT, GLOW) or not ok:
            lines.append(f'material {name}: technique {mm.get("techniqueSet")}, images {got}: {"ok" if ok else "WRONG"}')
        if not ok:
            bad.append(name)
    camo_ok = [c for c in camos if f'{MAT}_{c}' not in bad]
    lines.append(f'camo materials read back as the stock L96A1 camo materials with the Heron images: '
                 f'{len(camo_ok)} of {len(camos)} ({", ".join(camos)})')
    # camo models: same mesh as the base model, only the material name differs
    wrong = []
    for (new, c), name in camo_models.items():
        g1, b1 = glb(f'{un}/model_export/{name}_lod0.glb') if os.path.exists(f'{un}/model_export/{name}_lod0.glb')             else ({}, b'')
        g0, b0 = glb(f'{un}/model_export/{new}_lod0.glb')
        mats = [x.get('name') for x in g1.get('materials', [])]
        if b1 != b0 or f'{MAT}_{c}' not in mats or MAT in mats:
            wrong.append(name)
    lines.append(f'camo models: {len(camo_models) - len(wrong)} of {len(camo_models)} read back with the base model mesh '
                 f'and their camo material{"" if not wrong else "; WRONG: " + ", ".join(wrong)}')
    bad += wrong
    for n in use:
        p = f'{un}/images/{n}.dds'
        gi = dds_info(p) if os.path.exists(p) else None
        ok = bool(gi) and gi['w'] == IMAGES[n][2] and (IMAGES[n][3] or chk.mips_ok(chk.mips(p)))
        lines.append(f'image {n} read back: ' + (f'{gi["w"]}x{gi["h"]} {gi["fourcc"]} {gi["mips"]} level(s) '
                                                 f'{"ok" if ok else "WRONG"}' if gi else 'MISSING'))
        if not ok:
            bad.append(n)
    _, gw = fields(f'{un}/weapons/{WEAPON}') if os.path.exists(f'{un}/weapons/{WEAPON}') else ([], {})
    same = [k for k in wd if gw.get(k) != wd[k]]
    expect = {'tracerType', 'viewFlashEffect', 'worldFlashEffect', 'soundOverrides'} | {k for k in wd if k.startswith(('gunModel',
                                                                                                    'worldModel'))
                                                                      and wd[k]}
    ok = set(same) == expect and all(gw.get(k) == v for k, v in want_slots.items()) \
        and gw.get('attachments') == wd['attachments'] \
        and gw.get('soundOverrides') == wd['soundOverrides'].replace(MISSING_ALIAS, PRESENT_ALIAS) \
        and gw.get('animOverrides') == wd['animOverrides'] and gw.get('fxOverrides') == wd['fxOverrides']
    lines.append(f'weapon {WEAPON}: {slots} model slots on the Heron (plain + {len(camos)} camos), tracer {gw.get("tracerType")}, flashes '
                 f'{gw.get("viewFlashEffect")} / {gw.get("worldFlashEffect")}; fields that differ from stock: '
                 f'{len(same)} (expected {len(expect)}); attachments and overrides as stock: '
                 f'{"yes" if ok else "NO " + str(sorted(set(same) ^ expect))}')
    if not ok:
        bad.append('weapon')
    _, gt = fields(f'{un}/tracer/{TRACER}') if os.path.exists(f'{un}/tracer/{TRACER}') else ([], {})
    ok = bool(gt) and all(abs(float(gt[k]) - float(v)) < 1e-4 for k, v in td.items() if k != 'material')
    lines.append(f'tracer {TRACER}: width {td["beamWidth"]}, length {td["beamLength"]}, every shot, red: '
                 f'{"read back" if ok else "WRONG"}')
    if not ok:
        bad.append('tracer')
    for new, (j, changed, grown, stock) in fx.items():
        p = f'{un}/fx/{new}.json'
        gj = json.load(open(p, encoding='utf8')) if os.path.exists(p) else {}
        ok = bool(gj) and colours(gj) == colours(j)
        lines.append(f'fx {new}: {stock} with {changed} element(s) red, {grown} glow sprite(s) 1.8x: '
                     f'{"read back" if ok else "WRONG"}')
        if not ok:
            bad.append(new)
    p = f'{un}/soundaliases/{alias}.csv'
    rows = list(csv.reader(io.StringIO(open(p, encoding='utf8').read()))) if os.path.exists(p) else []
    gr = dict(zip(rows[0], rows[1])) if len(rows) == 2 else {}
    ok = gr.get('file') == SOUND and (int(gr.get('flags', '0'), 16) & 0x180) == 0x80 \
        and (int(gr.get('flags', '0'), 16) & 1) == (int(stock_flags, 16) & 1)
    lines.append(f'alias {alias}: file {gr.get("file")}, flags {gr.get("flags")} (loaded), {xma} B xma: '
                 f'{"read back" if ok else "WRONG"}')
    if not ok:
        bad.append('alias')
    same_as_stock = []
    for a in attach:
        p = f'{un}/attachment/{a}.json'
        gj = json.load(open(p, encoding='utf8')) if os.path.exists(p) else {}
        st = json.load(open(f'{CM}/attachment/{a}.json', encoding='utf8'))
        if full and a in SCOPES:
            ov = gj.get('adsOverlay', {})
            rest = {k: v for k, v in gj.items() if k != 'adsOverlay'} == {k: v for k, v in st.items()
                                                                          if k != 'adsOverlay'}
            ok = ov.get('shader') == 'cx_heron_scope_overlay' and ov.get('shaderLowRes') == \
                'cx_heron_scope_overlay_low_res' and rest
            lines.append(f'attachment {a}: scope picture {ov.get("shader")} / {ov.get("shaderLowRes")}, everything '
                         f'else as stock: {"yes" if ok else "NO"}')
        else:
            ok = gj == st
            same_as_stock.append(a)
        if not ok:
            bad.append(f'attachment {a}')
    lines.append(f'attachments read back equal to the stock files, field for field: {same_as_stock} '
                 f'{"" if not [b for b in bad if b.startswith("attachment")] else "SOME DIFFER"}')
    copied = [l for l in out.splitlines() if 'copied:' in l]
    lines.append(f'copied from stock zones: {len(copied)} {copied[:4] if copied else ""}')
    if copied:
        bad.append('stock copies')
    lines.append(f'mod.ff {os.path.getsize(ff)} B sha256 {sha256(ff)}')
    lines.append('VERIFY ' + ('OK' if not bad else 'FAILED: ' + ', '.join(bad[:12])))
    write(f'{bd}/verify.txt', '\n'.join(lines) + '\n')
    shutil.copyfile(f'{ROOT}/README.txt', f'{console}/README.txt')
    print(f'--- {mod}\n  ' + '\n  '.join(lines))
    return not bad


def tool(path, name, how):
    """the full path of a tool given on the command line or found on the PATH; stops with a clear message if not"""
    found = shutil.which(path) if path else None
    if not found:
        raise SystemExit(f'{name} not found ({path or "not on the PATH"}): {how}')
    return found.replace('\\', '/')


def save_model(shared):
    """--save-model: the generated models and the repainted textures become the committed source/model files:
    model/cx_heron.blend (one collection per model, textures assigned), then each part exported from it to
    model/<part>_lod0.glb, so the .blend and the .glb files hold the same meshes"""
    os.makedirs(f'{MODEL}/textures', exist_ok=True)
    if TEXDIR != f'{MODEL}/textures':
        for k in ('col', 'nml', 'spc', 'cos'):
            shutil.copyfile(f'{TEXDIR}/cx_heron_{k}.png', f'{MODEL}/textures/cx_heron_{k}.png')
    pairs = [f'{new}={shared}/blender/{new}_lod0.glb' for new, *_ in MODELS] \
        + [f'{new}_whole={shared}/whole/{new}_lod0.glb' for new in WHOLE]
    if os.path.exists(f'{MODEL}/cx_heron.blend'):
        shutil.move(f'{MODEL}/cx_heron.blend', f'{shared}/cx_heron.before.blend')   # kept in the build folder
    out = run([BLENDER, '-b', '--factory-startup', '--python', f'{SRC}/blender_assemble_heron.py', '--',
               f'{MODEL}/textures', f'{MODEL}/cx_heron.blend'] + pairs)
    out += run([BLENDER, '-b', f'{MODEL}/cx_heron.blend', '--python', f'{SRC}/blender_export_heron.py', '--', MODEL]
               + [m[0] for m in MODELS] + [f'{n}_whole' for n in WHOLE])
    write(f'{shared}/save_model.log', out)
    print('\n'.join(l for l in out.splitlines() if l.startswith('CXHERON')))


def main():
    global CM, OAT, BLENDER, TEXCONV, CONV, XMA2ENCODE, ZONES, OUT, MODE, TEXDIR
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--oat', required=True)
    p.add_argument('--dump', required=True)
    p.add_argument('--zones', required=True)
    p.add_argument('--from-blend', action='store_true')
    p.add_argument('--generate', action='store_true')
    p.add_argument('--repaint', action='store_true')
    p.add_argument('--save-model', action='store_true')
    p.add_argument('--blender', default='blender')
    p.add_argument('--texconv', default='texconv')
    p.add_argument('--xma2encode')
    p.add_argument('--out', default=f'{ROOT}/build')
    a = p.parse_args()
    if a.from_blend and a.generate:
        raise SystemExit('give --from-blend or --generate, not both')
    if (a.repaint or a.save_model) and not a.generate:
        raise SystemExit('--repaint and --save-model need --generate')
    MODE = 'generated' if a.generate else 'blend' if a.from_blend else 'repo'
    OAT = os.path.abspath(a.oat).replace('\\', '/')
    for exe in ('Linker.exe', 'Unlinker.exe', 'XenonImageConverter.exe'):
        if not os.path.isfile(f'{OAT}/{exe}'):
            raise SystemExit(f'{exe} not found in {OAT}: give --oat the OpenAssetTools IW5 Xbox folder')
    CONV = f'{OAT}/XenonImageConverter.exe'
    CM = os.path.abspath(a.dump).replace('\\', '/')
    if not os.path.isfile(f'{CM}/weapons/{WEAPON}'):
        raise SystemExit(f'{CM}/weapons/{WEAPON} not found: give --dump the unpacked common_mp folder')
    ZONES = os.path.abspath(a.zones).replace('\\', '/')
    for z in ('code_post_gfx_mp.ff', 'common_mp.ff'):
        if not os.path.isfile(f'{ZONES}/{z}'):
            raise SystemExit(f'{z} not found in {ZONES}: give --zones the folder with your console\'s zone files')
    if MODE != 'repo':
        BLENDER = tool(a.blender, 'Blender', 'give --blender <blender.exe> (Blender 4.5); it is needed for '
                                             '--from-blend and --generate')
    TEXCONV = tool(a.texconv, 'texconv', 'give --texconv <texconv.exe> (DirectXTex, github.com/microsoft/DirectXTex)')
    chk.TEXCONV = TEXCONV
    if a.xma2encode:
        XMA2ENCODE = tool(a.xma2encode, 'xma2encode', 'give the xma2encode.exe of the Xbox 360 SDK, or leave '
                                                      '--xma2encode out to use source/sounds/rail.xma')
    elif not os.path.isfile(f'{SRC}/sounds/rail.xma'):
        raise SystemExit('source/sounds/rail.xma is missing: give --xma2encode')
    OUT = os.path.abspath(a.out).replace('\\', '/')
    os.makedirs(OUT, exist_ok=True)
    for d in ('shared', 'cx_heron', 'cx_heron_b', 'console', 'camo'):
        if os.path.exists(f'{OUT}/{d}'):
            fresh(f'{OUT}/{d}')
    shared = f'{OUT}/shared'
    os.makedirs(shared)
    l1, b1 = {'repo': models_from_repo, 'blend': models_from_blend, 'generated': models_generated}[MODE](shared)
    TEXDIR = f'{MODEL}/textures'
    if a.repaint:
        out = run([sys.executable, '-I', f'{SRC}/paint_heron.py', f'{shared}/tris.json', f'{shared}/textures'])
        l1.append(out.strip())
        for n in IMAGES:
            if not os.path.exists(f'{shared}/textures/{n}.png'):
                shutil.copyfile(f'{MODEL}/textures/{n}.png', f'{shared}/textures/{n}.png')
        TEXDIR = f'{shared}/textures'
    l3, b3 = check_models(shared)
    l2, b2 = images(shared)
    # the camo contact sheet: the default look and every stock camo on the Heron, beside the stock L96A1
    os.makedirs(f'{OUT}/camo', exist_ok=True)
    out = run([sys.executable, '-I', f'{SRC}/camo_preview.py', '--dump', CM, '--heron',
               f'{shared}/whole/viewmodel_cx_heron_lod0.glb', '--textures', TEXDIR, '--out',
               f'{OUT}/camo/camo_sheet.png', '--json', f'{OUT}/camo/camo_sheet.json'])
    write(f'{OUT}/camo/camo_preview.log', out)
    l4 = [f'camo sheet: {l}' for l in out.strip().splitlines()]
    b4 = ['camo sheet flags'] if not out.strip().endswith('flags: 0') else []
    if a.save_model:
        save_model(shared)
    pre_lines, pre_bad = l1 + l3 + l2 + l4, b1 + b3 + b2 + b4
    ok = build('cx_heron', True, shared, pre_lines, pre_bad)
    ok &= build('cx_heron_b', False, shared, pre_lines, pre_bad)
    if not ok:
        sys.exit(1)
    print('ALL VERIFY OK')


if __name__ == '__main__':
    main()
