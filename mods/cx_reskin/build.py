r"""Builds the cx_reskin mod for CodXe IW5 (Modern Warfare 3, Xbox 360, title update 24): a model swap.

    python build.py --oat <OpenAssetTools folder> --gsc-tool <gsc-tool.exe> --dump <mp_dome dump>
                    --zones <zone folder> [--out <folder>]

  --oat       OpenAssetTools for IW5 Xbox with the model fixes (Linker.exe, Unlinker.exe, XenonImageConverter.exe)
  --gsc-tool  gsc-tool 1.4.10 (https://github.com/xensik/gsc-tool), the script compiler
  --dump      mp_dome.ff unpacked with that Unlinker (`Unlinker.exe -o <folder> mp_dome.ff`): the folder that holds
              xmodel/, model_export/, materials/ and images/. The six stock models are copied from it
  --zones     a folder with code_post_gfx_mp.ff and common_mp.ff copied from your own console (the Linker loads them,
              so every stock asset the mod uses becomes a reference)
  --out       where the build goes (default: a folder "build" next to this file). An older build in it is moved to
              <out>/_aside, never deleted

What it makes (every asset under a NEW name; no stock asset is replaced):
  xmodel mp_body_cx_reskin_allies     copy of mp_body_delta_elite_assault_aa (Delta Force), 4 LODs
  xmodel head_cx_reskin_allies        copy of head_delta_elite_a
  xmodel viewhands_cx_reskin_allies   copy of viewhands_delta (first-person arms)
  xmodel mp_body_cx_reskin_axis       copy of mp_body_russian_military_lmg_a (Spetsnaz LMG class body), 4 LODs
  xmodel head_cx_reskin_axis          copy of head_russian_military_aa
  xmodel viewhands_cx_reskin_axis     copy of viewhands_russian_a
  13 materials mq/mtl_cx_reskin_* (copies of the stock materials, only the images changed; technique sets of
  common_mp by reference), 32 images cx_reskin_* (our pictures from textures/, laid out in atlases, see ATLASES),
  and the script scripts/cx_reskin, which sets the team's body, head and hands on every player.

Mesh, bones and skin weights of each model are the stock ones byte for byte. Only two things change in the copied
.glb files: the material names, and the texture coordinates of the surfaces whose pictures share one atlas image
(u' = cell x + u * cell width, v' = cell y + v * cell height). The atlases keep the number of new materials (13) and
images (32) low: the busiest map (Resistance) has about 20 free material slots of 4704, and every mod.ff is loaded
on every map.

Steps: the six models (.glb + JSON), the atlases (DDS with every mip level, XenonImageConverter), the materials, the
script (tools/build_script.py), the link (tools/zone/link_mod.py: three links, stock assets as references), then a
read-back check of the linked mod.ff (verify.txt): only our models, surfaces, materials, images and the script are
full entries; every model has the stock LOD count, distances, bones and triangles per material; every material
equals its source; every image holds the same data at every mip level.
Copy <out>/console/mods/cx_reskin to Hdd:\Games\Modern Warfare 3\_codxe\games\iw5\mods\cx_reskin\ and add
"cx_reskin" to base_mods in codxe.json.

Needs numpy and Pillow 11.2 or later (pip install numpy pillow).
"""
import argparse
import copy
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import time

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, '..', '..', 'tools'))  # mods/<mod> in the repository, source/<mod> in the zip
sys.path.insert(0, os.path.join(TOOLS, 'images'))
sys.path.insert(0, os.path.join(TOOLS, 'lib'))
import gltfio  # noqa: E402
import make_dds  # noqa: E402

MOD = 'cx_reskin'
SCRIPT = 'scripts/cx_reskin.gsc'
SEMANTIC = {'colorMap': 2, 'normalMap': 5, 'specularMap': 8}
HEAT_HASH = 1938402404  # the thermal colour map slot of body and head materials, stored by name hash
HEAT_IMAGE = 'cx_reskin_heat'

# new model: (stock model, type)
MODELS = {
    'mp_body_cx_reskin_allies': ('mp_body_delta_elite_assault_aa', 'animated'),
    'head_cx_reskin_allies': ('head_delta_elite_a', 'animated'),
    'viewhands_cx_reskin_allies': ('viewhands_delta', 'viewhands'),
    'mp_body_cx_reskin_axis': ('mp_body_russian_military_lmg_a', 'animated'),
    'head_cx_reskin_axis': ('head_russian_military_aa', 'animated'),
    'viewhands_cx_reskin_axis': ('viewhands_russian_a', 'viewhands'),
}

# Atlases: colour size, colour format, and the cell (x, y, w, h in colour pixels) of each stock colour image. The
# normal map is half the colour size, the specular map a quarter (both scaled with the same cells). nml/spc None:
# the material uses $identitynormalmap / no own specular atlas is made for that slot.
ATLASES = {
    'allies_body': {'size': (1024, 1024), 'fmt': 'DXT1', 'cells': {
        'sandman_delta_upperbody_col': (0, 0, 512, 512),
        'sandman_delta_arms_col': (512, 0, 512, 512),
        'sandman_delta_loadout_col': (0, 512, 512, 512)}},
    'allies_legs': {'size': (512, 512), 'fmt': 'DXT1', 'cells': {   # its texture coordinates tile past 1: own image
        'sandman_delta_lowerbody_col': (0, 0, 512, 512)}},
    'allies_head': {'size': (1024, 1024), 'fmt': 'DXT1', 'cells': {
        'delta_head_b_col': (0, 0, 512, 512),
        'delta_headgear_b_col': (512, 0, 512, 512),
        'delta_headgear_d_col': (0, 512, 512, 512),
        'hazel_eye_a_col': (512, 512, 128, 128)}},
    'allies_lens': {'size': (256, 256), 'fmt': 'DXT5', 'nml': None, 'cells': {
        'delta_alpha_b_col': (0, 0, 256, 256)}},
    'allies_hands': {'size': (2048, 1024), 'fmt': 'DXT1', 'cells': {
        'viewmodel_delta_glove_col': (0, 0, 1024, 1024),
        'viewmodel_delta_sleeve_col': (1024, 0, 1024, 1024)}},
    'allies_knuckle': {'size': (256, 256), 'fmt': 'DXT5', 'cells': {
        'viewmodel_delta_alpha_col': (0, 0, 256, 256)}},
    'axis_body': {'size': (2048, 1024), 'fmt': 'DXT1', 'cells': {
        'russian_military_upper_body_a_col': (0, 0, 1024, 512),
        'russian_military_lower_body_a_col': (1024, 0, 512, 512),
        'russian_military_head_d_col': (1536, 0, 512, 512),
        'russian_military_rpg_a_col': (0, 512, 512, 256),
        'russian_military_lmg_a_col': (512, 512, 512, 256),
        'russian_military_smg_a_col': (1024, 512, 512, 256),
        'russian_military_assault_a_col': (1536, 512, 512, 256),
        'russian_military_hands_a_col': (0, 768, 256, 256),
        'russian_military_leatherboots_a_col': (256, 768, 256, 256)}},
    'axis_head': {'size': (1024, 1024), 'fmt': 'DXT1', 'cells': {
        'russian_military_head_a_col': (0, 0, 512, 512),
        'russian_military_headgear_g_col': (512, 0, 512, 512),
        'henchmen_eye_a_col': (0, 512, 128, 128)}},
    'axis_helmet': {'size': (512, 512), 'fmt': 'DXT1', 'cells': {   # tiles past 1: own image
        'russian_military_headgear_a_col': (0, 0, 512, 512)}},
    'axis_goggles': {'size': (512, 256), 'fmt': 'DXT5', 'nml': None, 'cells': {
        'russian_military_alpha_a_col': (0, 0, 512, 256)}},
    'axis_hands': {'size': (2048, 1024), 'fmt': 'DXT1', 'cells': {
        'viewmodel_rissian_glove_col': (0, 0, 1024, 1024),
        'viewmodel_russian_sleeve_col_a': (1024, 0, 1024, 1024)}},
}

# new material: (atlas, stock materials it takes the place of; the first is the template: technique set, state
# bits, sort key and constants are copied from it)
MATERIALS = {
    'mq/mtl_cx_reskin_allies_body': ('allies_body', ['mq/mtl_sandman_delta_upperbody', 'mq/mtl_sandman_delta_arm',
                                                     'mq/mtl_sandman_delta_loadout']),
    'mq/mtl_cx_reskin_allies_body_b': ('allies_body', ['mq/mtl_sandman_delta_upperbody_skin',
                                                       'mq/mtl_sandman_delta_loadout_metal']),
    'mq/mtl_cx_reskin_allies_legs': ('allies_legs', ['mq/mtl_sandman_delta_lowerbody']),
    'mq/mtl_cx_reskin_allies_head': ('allies_head', ['mq/mtl_delta_head_b', 'mq/mtl_delta_woodland_headgear_b',
                                                     'mq/mtl_delta_woodland_headgear_d', 'mq/mtl_hazel_eye_a']),
    'mq/mtl_cx_reskin_allies_lens': ('allies_lens', ['mq/mtl_delta_eyeglass_b']),
    'mq/mtl_cx_reskin_allies_hands': ('allies_hands', ['mq/mtl_viewmodel_delta_glove',
                                                       'mq/mtl_viewmodel_delta_sleeve']),
    'mqc/mtl_cx_reskin_allies_knuckle': ('allies_knuckle', ['mqc/mtl_viewmodel_delta_alpha']),
    'mq/mtl_cx_reskin_axis_body': ('axis_body', ['mq/mtl_russian_military_upper_body_a',
                                                 'mq/mtl_russian_military_lower_body_a',
                                                 'mq/mtl_russian_military_head_d', 'mq/mtl_russian_military_rpg_a',
                                                 'mq/mtl_russian_military_lmg_a', 'mq/mtl_russian_military_smg_a',
                                                 'mq/mtl_russian_military_assault_a',
                                                 'mq/mtl_russian_military_hands_a',
                                                 'mq/mtl_russian_military_boots_a']),
    'mq/mtl_cx_reskin_axis_head': ('axis_head', ['mq/mtl_russian_military_head_a', 'mq/mtl_russian_military_eye_a']),
    'mq/mtl_cx_reskin_axis_headgear': ('axis_head', ['mq/mtl_russian_military_headgear_g']),
    'mq/mtl_cx_reskin_axis_helmet': ('axis_helmet', ['mq/mtl_russian_military_headgear_a']),
    'mq/mtl_cx_reskin_axis_goggles': ('axis_goggles', ['mq/mtl_russian_military_alpha_a']),
    'mq/mtl_cx_reskin_axis_hands': ('axis_hands', ['mq/mtl_viewmodel_russian_glove',
                                                   'mq/mtl_viewmodel_russian_sleeve_a']),
}
KEPT_MATERIALS = ['mq/mtl_shiny_lense_eye']  # common_mp, stays a reference (the cornea layer over the Russian eye)

# specular images of common_mp that a map dump does not hold: a flat value (RGB spec, alpha gloss; mean of the
# stock image) fills that cell
FLAT_SPEC = {'~generic_eye_spc-rgb&generic_~8a7d9489': (60, 60, 60, 200)}

REFERENCES = ['techniqueset,,mq_l_sm_heat_r0c0n0s0p0_sat', 'techniqueset,,mq_l_sm_heat_r0c0n0s0_sat',
              'techniqueset,,mq_l_sm_heat_b0c0n0s0p0_sat', 'techniqueset,,mq_l_sm_r0c0n0s0p0_sat',
              'techniqueset,,mqc_l_sm_b0c0n0s0p0_sat', 'image,,$identitynormalmap',
              'material,,mq/mtl_shiny_lense_eye']


def run(args, cwd=None):
    r = subprocess.run(args, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace',
                       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    return r.returncode, r.stdout


def exe(oat, name):
    for n in (name + '.exe', name):
        if os.path.isfile(os.path.join(oat, n)):
            return os.path.join(oat, n)
    sys.exit(f'{name} not found in {oat}')


def png_name(image):
    return image.replace('&', '+') + '.png'


def slot_of(t):
    """'colorMap' / 'normalMap' / 'specularMap' / 'heat' for one texture entry of a material JSON."""
    if t.get('nameHash') == HEAT_HASH:
        return 'heat'
    return t.get('name') or t.get('semantic')


def image_names(atlas):
    a = ATLASES[atlas]
    nml = '$identitynormalmap' if 'nml' in a and a['nml'] is None else f'cx_reskin_{atlas}_nml'
    return {'colorMap': f'cx_reskin_{atlas}_col', 'normalMap': nml, 'specularMap': f'cx_reskin_{atlas}_spc',
            'heat': HEAT_IMAGE}


# ------------------------------------------------------------------------------------------------ images ---------
def stock_picture(dump, name):
    p = os.path.join(dump, 'images', name + '.dds')
    if not os.path.isfile(p):
        return None
    return np.asarray(Image.open(p).convert('RGBA')).astype(np.float32)


def our_picture(name):
    p = os.path.join(HERE, 'textures', png_name(name))
    if not os.path.isfile(p):
        return None
    return make_dds.load(p)


def build_atlases(dump, mats, work, assets, oat, log):
    """Writes every atlas (colour, normal, specular) as DDS and .xbox360.img; returns {image name: dds path}."""
    conv = exe(oat, 'XenonImageConverter')
    dds_dir = os.path.join(work, 'dds')
    os.makedirs(dds_dir)
    os.makedirs(os.path.join(assets, 'images'))
    written = {}

    def write(name, a, fmt, semantic):
        path = os.path.join(dds_dir, name + '.dds')
        make_dds.save_dds(a, path, fmt)
        rc, text = run([conv, '--semantic', str(semantic), name + '.dds'], cwd=dds_dir)
        img = os.path.join(dds_dir, name + '.xbox360.img')
        if rc or not os.path.isfile(img):
            print(text)
            sys.exit(f'XenonImageConverter failed on {name}')
        shutil.move(img, os.path.join(assets, 'images', name + '.xbox360.img'))
        written[name] = path
        w, h, f, n, _c = make_dds.info(path)
        log.append(f'{name}: {w}x{h} {f}, {n} levels, {os.path.getsize(path) - (148 if f == "BC5" else 128)} bytes')

    # which stock normal / specular image belongs to each stock colour image (from the stock materials)
    slots = {}
    for _new, (atlas, stock) in MATERIALS.items():
        for sm in stock:
            tex = {slot_of(t): t['image'] for t in mats[sm]['textures']}
            slots.setdefault(tex['colorMap'], {'normalMap': tex.get('normalMap'), 'specularMap': tex.get('specularMap')})

    for atlas, a in ATLASES.items():
        W, H = a['size']
        names = image_names(atlas)
        col = np.zeros((H, W, 4), np.float32)
        col[..., :3], col[..., 3] = 96.0, 255.0
        nml = np.zeros((H // 2, W // 2, 4), np.float32)
        nml[..., :2], nml[..., 3] = 128.0, 255.0
        spc = np.zeros((H // 4, W // 4, 4), np.float32)
        for cname, (x, y, w, h) in a['cells'].items():
            src = our_picture(cname)
            origin = 'ours'
            if src is None:
                src, origin = stock_picture(dump, cname), 'stock'
            if src is None:
                sys.exit(f'{cname}: not in textures/ and not in the dump ({dump}/images)')
            if a['fmt'] == 'DXT1':
                # Pillow's DXT encoder rounds the 5/6-bit ends down (dark greys turn green): +2/+1/+2 brings the
                # encoded mean back to the picture's (measured on flat greys)
                src = src.copy()
                src[..., :3] += np.array([2.0, 1.0, 2.0], np.float32)
            col[y:y + h, x:x + w] = make_dds.resize(src, (w, h))
            log.append(f'  {atlas} colour cell {cname} ({origin}): {w}x{h} at {x},{y}')
            nm = slots[cname]['normalMap']
            if names['normalMap'] != '$identitynormalmap':
                if nm and nm != '$identitynormalmap':
                    n = stock_picture(dump, nm)
                    if n is None:
                        sys.exit(f'{nm}: the normal map of {cname} is not in the dump')
                    nml[y // 2:(y + h) // 2, x // 2:(x + w) // 2] = make_dds.resize(n, (w // 2, h // 2))
                # an image with $identitynormalmap (the eyes) keeps the flat 128/128 normal in its cell
            sn = slots[cname]['specularMap']
            s = our_picture(sn) if sn else None
            if s is None and sn:
                s = stock_picture(dump, sn)
            if s is None and sn in FLAT_SPEC:
                s = np.zeros((4, 4, 4), np.float32) + np.array(FLAT_SPEC[sn], np.float32)
            if s is None:
                sys.exit(f'{sn}: the specular map of {cname} is not in textures/ or the dump')
            spc[y // 4:(y + h) // 4, x // 4:(x + w) // 4] = make_dds.resize(s, (w // 4, h // 4))
        write(names['colorMap'], col, a['fmt'], SEMANTIC['colorMap'])
        if names['normalMap'] != '$identitynormalmap':
            write(names['normalMap'], nml, 'BC5', SEMANTIC['normalMap'])
        write(names['specularMap'], spc, 'DXT5', SEMANTIC['specularMap'])

    # one thermal picture for every body and head material: flat light grey (warm in thermal sights)
    heat = np.zeros((16, 16, 4), np.float32) + np.array([170.0, 170.0, 170.0, 255.0], np.float32)
    write(HEAT_IMAGE, heat, 'DXT1', SEMANTIC['colorMap'])
    return written


# ------------------------------------------------------------------------------------------------ materials ------
def stock_materials(dump):
    out = {}
    for _new, (_atlas, stock) in MATERIALS.items():
        for sm in stock:
            p = os.path.join(dump, 'materials', sm + '.json')
            if not os.path.isfile(p):
                sys.exit(f'{p} not found (is --dump the Unlinker output of mp_dome.ff?)')
            out[sm] = json.load(open(p, encoding='utf8'))
    return out


def write_materials(mats, assets, log):
    for new, (atlas, stock) in MATERIALS.items():
        tmpl = copy.deepcopy(mats[stock[0]])
        names = image_names(atlas)
        for t in tmpl['textures']:
            t['image'] = names[slot_of(t)]
        for other in stock[1:]:
            o = mats[other]
            diff = [k for k in ('techniqueSet', 'stateBits', 'sortKey', 'cameraRegion', 'constants', 'gameFlags')
                    if o.get(k) != mats[stock[0]].get(k)]
            if diff:
                log.append(f'  {new}: {other} differs from the template {stock[0]} in {", ".join(diff)} '
                           f'(the template\'s values are used)')
        p = os.path.join(assets, 'materials', new + '.json')
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf8', newline='\n') as f:
            json.dump(tmpl, f, indent=4)


# ------------------------------------------------------------------------------------------------ models ---------
def cell_of(stock_mat, mats):
    """(new material, (u0, v0, du, dv) or None) for a stock material name; None = texture coordinates unchanged."""
    for new, (atlas, stock) in MATERIALS.items():
        if stock_mat in stock:
            a = ATLASES[atlas]
            W, H = a['size']
            col = next(t['image'] for t in mats[stock_mat]['textures'] if slot_of(t) == 'colorMap')
            x, y, w, h = a['cells'][col]
            if (x, y, w, h) == (0, 0, W, H):
                return new, None
            return new, (x / W, y / H, w / W, h / H)
    if stock_mat in KEPT_MATERIALS:
        return stock_mat, None
    sys.exit(f'material {stock_mat} has no place in MATERIALS')


def copy_glb(src, dst, mats):
    """The stock .glb with its materials renamed and, per surface, its texture coordinates moved into the atlas cell.
    Every other byte of the buffer stays; a moved surface gets a new TEXCOORD_0 accessor at the end of the buffer."""
    j, buf = gltfio.load(src)
    buf = bytearray(buf)
    new_names = [cell_of(m['name'], mats) for m in j['materials']]
    made = {}
    for mesh in j['meshes']:
        for pr in mesh['primitives']:
            _new, cell = new_names[pr['material']]
            if cell is None:
                continue
            key = (pr['attributes']['TEXCOORD_0'], cell)
            if key not in made:
                uv = gltfio.accessor(j, bytes(buf), key[0]).astype(np.float64).reshape(-1, 2)
                u0, v0, du, dv = cell
                out = np.stack([u0 + uv[:, 0] * du, v0 + uv[:, 1] * dv], -1).astype(np.float32)
                while len(buf) % 4:
                    buf.append(0)
                j['bufferViews'].append({'buffer': 0, 'byteOffset': len(buf), 'byteLength': out.nbytes})
                buf += out.tobytes()
                j['accessors'].append({'bufferView': len(j['bufferViews']) - 1, 'componentType': 5126,
                                       'count': int(out.shape[0]), 'type': 'VEC2'})
                made[key] = len(j['accessors']) - 1
            # this surface's own vertices must lie inside [0, 1] before the move (no tiling)
            idx = np.unique(gltfio.accessor(j, bytes(buf), pr['indices']).astype(np.int64).ravel())
            uv = gltfio.accessor(j, bytes(buf), key[0]).reshape(-1, 2)[idx]
            if uv.min() < -0.002 or uv.max() > 1.002:
                sys.exit(f'{src}: a surface of {j["materials"][pr["material"]]["name"]} tiles past 0..1 '
                         f'({uv.min():.3f}..{uv.max():.3f}); give it an own image instead of an atlas cell')
            pr['attributes']['TEXCOORD_0'] = made[key]
    for m, (new, _cell) in zip(j['materials'], new_names):
        m['name'] = new
    while len(buf) % 4:
        buf.append(0)
    j['buffers'] = [{'byteLength': len(buf)}]
    js = json.dumps(j, separators=(',', ':')).encode('utf8')
    js += b' ' * (-len(js) % 4)
    body = struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(buf), b'BIN\0') + bytes(buf)
    with open(dst, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 12 + len(body)) + body)
    return len(made)


def write_models(dump, mats, assets, log):
    os.makedirs(os.path.join(assets, 'xmodel'))
    os.makedirs(os.path.join(assets, 'model_export'))
    for new, (stock, typ) in MODELS.items():
        p = os.path.join(dump, 'xmodel', stock + '.json')
        if not os.path.isfile(p):
            sys.exit(f'{p} not found (is --dump the Unlinker output of mp_dome.ff?)')
        src = json.load(open(p, encoding='utf8'))
        out = dict(src)
        out['type'] = typ  # arms must be "viewhands" (older dumps say "animated"; built that way they draw as spikes)
        out['lods'] = []
        moved = 0
        for i, lod in enumerate(src['lods']):
            name = f'{new}_lod{i}'
            moved += copy_glb(os.path.join(dump, lod['file']), os.path.join(assets, 'model_export', name + '.glb'), mats)
            out['lods'].append({k: v for k, v in lod.items() if k != 'surfaces'} | {'file': f'model_export/{name}.glb'})
        with open(os.path.join(assets, 'xmodel', new + '.json'), 'w', encoding='utf8', newline='\n') as f:
            json.dump(out, f, indent=4)
        log.append(f'{new}: copy of {stock} ({typ}), {len(out["lods"])} LODs, {moved} texture coordinate sets moved')


# ------------------------------------------------------------------------------------------------ check ----------
def dds_levels(path):
    """[(width, height, raw bytes)] of every level of a DXT1 / DXT5 / BC5 DDS."""
    d = open(path, 'rb').read()
    w, h, fmt, n, _c = make_dds.info(path)
    off = 148 if d[84:88] == b'DX10' else 128
    bpb = 8 if fmt == 'DXT1' else 16
    out = []
    for _ in range(n):
        size = max(1, (w + 3) // 4) * max(1, (h + 3) // 4) * bpb
        out.append((w, h, d[off:off + size]))
        off += size
        w, h = max(1, w // 2), max(1, h // 2)
    return fmt, out


def glb_summary(path):
    j, buf = gltfio.load(path)
    bones = [j['nodes'][k]['name'] for k in j['skins'][0]['joints']]
    tris = {}
    for n in j['nodes']:
        if 'mesh' in n:
            for pr in j['meshes'][n['mesh']]['primitives']:
                m = j['materials'][pr['material']]['name']
                tris[m] = tris.get(m, 0) + len(gltfio.accessor(j, buf, pr['indices']).ravel()) // 3
    return bones, tris


def verify(dump, assets, unlinked, listing, images, script_bin, script_name):
    lines, fails = [], []
    # 1. full entries are ours only
    full = [ln.strip() for ln in listing.splitlines() if re.match(r'^[a-z]+, [^,]', ln)]
    refs = [ln.strip() for ln in listing.splitlines() if re.match(r'^[a-z]+, ,', ln)]
    foreign = [e for e in full if 'cx_reskin' not in e.split(', ', 1)[1] and not e.startswith('scriptstrings')]
    lines.append(f'listing: {len(full)} full entries, {len(refs)} references')
    for kind in ('xmodel', 'xmodelsurfs', 'material', 'image', 'scriptfile'):
        got = sorted(e.split(', ', 1)[1] for e in full if e.startswith(kind + ', '))
        lines.append(f'  full {kind}: {len(got)}: {", ".join(got)}')
    lines.append('  references: ' + ', '.join(e.split(', ,', 1)[1] for e in refs))
    if foreign:
        fails.append('stock asset copied: ' + ', '.join(foreign))
    # 2. models
    for new, (stock, typ) in MODELS.items():
        sj = json.load(open(os.path.join(dump, 'xmodel', stock + '.json'), encoding='utf8'))
        uj = json.load(open(os.path.join(unlinked, 'xmodel', new + '.json'), encoding='utf8'))
        same = [lod['distance'] for lod in sj['lods']] == [lod['distance'] for lod in uj['lods']]
        lines.append(f'{new} (from {stock}): type {uj.get("type")}, {len(uj["lods"])} LODs (stock {len(sj["lods"])}), '
                     f'distances {"same" if same else "DIFFERENT"}')
        if not same or len(uj['lods']) != len(sj['lods']) or uj.get('type') != typ:
            fails.append(f'{new} LODs/type')
        for i, lod in enumerate(uj['lods']):
            sb, st = glb_summary(os.path.join(dump, sj['lods'][i]['file']))
            ab, at = glb_summary(os.path.join(assets, 'model_export', f'{new}_lod{i}.glb'))
            ub, ut = glb_summary(os.path.join(unlinked, lod['file']))
            bones_ok = sb == ub
            tris_ok = at == ut and sum(st.values()) == sum(ut.values())
            lines.append(f'  lod{i}: {len(ub)} bones {"same names and order as stock" if bones_ok else "DIFFERENT"}; '
                         f'{sum(ut.values())} triangles (stock {sum(st.values())}); per material {ut}')
            if not (bones_ok and tris_ok):
                fails.append(f'{new} lod{i}')
    # 3. materials
    for new in MATERIALS:
        sj = json.load(open(os.path.join(assets, 'materials', new + '.json'), encoding='utf8'))
        uj = json.load(open(os.path.join(unlinked, 'materials', new + '.json'), encoding='utf8'))
        st = sorted((slot_of(t), t['image']) for t in sj['textures'])
        ut = sorted((slot_of(t), t['image']) for t in uj['textures'])
        keys = ('techniqueSet', 'stateBits', 'sortKey', 'cameraRegion', 'constants', 'gameFlags', 'materialType')
        diff = [k for k in keys if sj.get(k) != uj.get(k)] + (['textures'] if st != ut else [])
        lines.append(f'material {new}: {"same as the source" if not diff else "differs in " + str(diff)}; {ut}')
        if diff:
            fails.append(new)
    # 4. images, every level
    total = 0
    for name, path in sorted(images.items()):
        u = os.path.join(unlinked, 'images', name + '.dds')
        if not os.path.isfile(u):
            fails.append(f'image {name} missing')
            lines.append(f'image {name}: MISSING in the unlinked zone')
            continue
        fa, la = dds_levels(path)
        fb, lb = dds_levels(u)
        same = fa == fb and len(la) == len(lb) and all(x == y for x, y in zip(la, lb))
        size = sum(len(x[2]) for x in la)
        total += size
        lines.append(f'image {name}: {la[0][0]}x{la[0][1]} {fa}, {len(la)} levels, {size} bytes; every level the '
                     f'same after the round trip: {"yes" if same else "NO"}')
        if not same:
            fails.append(f'image {name}')
    lines.append(f'images: {len(images)}, {total} bytes ({total / 1048576:.2f} MB) of pixel data in the zone')
    # 5. script
    sb = open(script_bin, 'rb').read()
    ub = open(os.path.join(unlinked, script_name + '.gscbin'), 'rb').read()
    same = sb[4:] == ub[len(script_name) + 1:]
    lines.append(f'script {script_name}: payload {"identical" if same else "DIFFERENT"}')
    if not same:
        fails.append('script')
    lines.append('VERIFY ' + ('OK' if not fails else 'FAILED: ' + '; '.join(fails)))
    return lines, fails, total


# ------------------------------------------------------------------------------------------------ main -----------
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--oat', required=True)
    p.add_argument('--gsc-tool', required=True)
    p.add_argument('--dump', required=True)
    p.add_argument('--zones', required=True)
    p.add_argument('--out', default=os.path.join(HERE, 'build'))
    a = p.parse_args()
    out, dump = os.path.abspath(a.out), os.path.abspath(a.dump)
    zones = [os.path.join(a.zones, z) for z in ('code_post_gfx_mp.ff', 'common_mp.ff')]
    for f in zones + [a.gsc_tool, os.path.join(TOOLS, 'zone', 'link_mod.py'), os.path.join(TOOLS, 'build_script.py')]:
        if not os.path.isfile(f):
            sys.exit(f'not found: {f}')
    for name in ('Linker', 'Unlinker', 'XenonImageConverter'):
        exe(a.oat, name)
    if os.path.isdir(out) and os.listdir(out):
        aside = os.path.join(out, '_aside', time.strftime('%Y%m%d-%H%M%S'))
        os.makedirs(aside)
        for e in os.listdir(out):
            if e != '_aside':
                shutil.move(os.path.join(out, e), os.path.join(aside, e))
        print(f'older build moved to {aside}')
    work = os.path.join(out, 'work')
    mod_dir = os.path.join(work, 'mod')
    assets = os.path.join(mod_dir, 'assets')
    console = os.path.join(out, 'console', 'mods', MOD)
    os.makedirs(assets)
    log = []

    mats = stock_materials(dump)
    log.append('== models')
    write_models(dump, mats, assets, log)
    log.append('== images')
    images = build_atlases(dump, mats, work, assets, a.oat, log)
    log.append('== materials')
    write_materials(mats, assets, log)

    rc, text = run([sys.executable, os.path.join(TOOLS, 'build_script.py'), '--gsc-tool', a.gsc_tool,
                    os.path.join(HERE, SCRIPT), '--out', assets])
    print(text.strip())
    if rc:
        sys.exit('the script build failed')
    script_name = SCRIPT[:-4]

    zone = ['// cx_reskin: six new models (copies of stock Delta Force and Spetsnaz models), their materials and',
            '// images, and the script that sets them. Stock assets are references.'] + REFERENCES + \
           [f'xmodel,{m}' for m in MODELS] + [f'scriptfile,{script_name}']
    with open(os.path.join(mod_dir, 'zone.txt'), 'w', newline='\n') as f:
        f.write('\n'.join(zone) + '\n')

    link = os.path.join(work, 'link')
    rc, text = run([sys.executable, os.path.join(TOOLS, 'zone', 'link_mod.py'), '--oat', a.oat, '--mod', mod_dir,
                    '--load', zones[0], '--load', zones[1], '--out', console, '--build', link])
    print(text.strip())
    if rc:
        sys.exit('the link failed (see work/link/linker*.log)')
    listing = open(os.path.join(link, 'list.log'), encoding='utf8', errors='replace').read()
    shutil.copyfile(os.path.join(link, 'list.log'), os.path.join(out, 'list.log'))

    lines, fails, total = verify(dump, assets, os.path.join(link, 'unlink-final'), listing, images,
                                 os.path.join(assets, script_name + '.gscbin'), script_name)
    with open(os.path.join(out, 'verify.txt'), 'w', encoding='utf8', newline='\n') as f:
        f.write('\n'.join(log + ['== read-back check of mod.ff'] + lines) + '\n')
    print('\n'.join(lines[-3:]))

    rows = []
    for root, _d, files in os.walk(console):
        for fn in sorted(files):
            pth = os.path.join(root, fn)
            rows.append(f'{hashlib.sha256(open(pth, "rb").read()).hexdigest()}  '
                        f'{os.path.relpath(pth, console).replace(os.sep, "/")}')
    with open(os.path.join(out, 'SHA256SUMS.txt'), 'w', newline='\n') as f:
        f.write('\n'.join(sorted(rows, key=lambda r: r[66:])) + '\n')
    data = open(os.path.join(console, 'mod.ff'), 'rb').read()
    print(f'console/mods/{MOD}/mod.ff: {len(data)} bytes, SHA-256 {hashlib.sha256(data).hexdigest()}')
    print(f'verify.txt: {os.path.join(out, "verify.txt")}')
    if fails:
        sys.exit('the read-back check failed: ' + '; '.join(fails))


if __name__ == '__main__':
    main()
