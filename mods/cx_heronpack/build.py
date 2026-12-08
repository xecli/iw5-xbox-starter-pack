r"""cx_heronpack: the S1 Heron as a CodXe IW5 weapon pack, an extra sniper rifle in Create a Class.

    python build.py --oat <OpenAssetTools folder> --dump <unpacked common_mp folder> --zones <zone folder>
                    [--from-blend --blender <blender.exe>] [--texconv <texconv.exe>] [--xma2encode <xma2encode.exe>]
                    [--out <folder>]

  --oat         the folder of OpenAssetTools for IW5 Xbox (Linker.exe, Unlinker.exe, XenonImageConverter.exe)
  --dump        the stock zone common_mp unpacked with that Unlinker (`Unlinker.exe -o <folder> common_mp.ff`)
  --zones       a folder with code_post_gfx_mp.ff and common_mp.ff copied from your own console (the Linker loads
                them; the stat bars and Create-a-Class entries come from code_post_gfx_mp's statsTable)
  --from-blend  export the models from ../cx_heron/source/model/cx_heron.blend first (after you edited it)
  --blender     Blender 4.5, for --from-blend (default: blender on the PATH)
  --texconv     DirectXTex texconv (default: texconv on the PATH)
  --xma2encode  only after you replace ../cx_heron/source/sounds/rail.wav (Xbox 360 SDK, not a public download)
  --out         where the build goes (default: a folder "build" next to this file). An older build in it is moved
                to <out>/_aside, never deleted

The Heron's model, textures, scope picture, sound and effect colours are the ones of the cx_heron example
(../cx_heron/source); this build reads them from there and uses cx_heron's build.py for the shared steps (models,
images, camo sheet). What differs: nothing stock is replaced. The pack adds one new weapon, iw5_cxheron_mp, a copy
of the stock L96A1 (L118A in the menus) with the Heron's models, and writes weapons.json for CodXe IW5:

  weapon iw5_cxheron_mp        the stock iw5_l96a1_mp file with the plain and 13 camo model slots on the Heron,
                               tracer cx_heron, the red muzzle flashes, its own player fire alias, its own name
                               string, and the two scope attachments under its own names; damage, range, timings,
                               animations and the other attachments are the L96A1's
  attachment cxheronscope, cxheronscopevz
                               the stock l96a1scope / l96a1scopevz with the Heron's scope models and scope picture
                               (the class script gives a sniper rifle "<name>scope", and the Variable Zoom
                               Create-a-Class attachment becomes "<name>scopevz")
  attachment acog, thermal, silencer03, xmags, heartbeat   unchanged copies of the stock files (the Linker needs them)
  xmodel viewmodel_cx_heron_scope, weapon_cx_heron_scope   the Heron's scope under new names (cx_heron puts it
                               in the place of the stock L96A1 scope; here the stock scope stays as it is)
  sound weap_cxheron_fire_plr  a new player fire alias (the stock row of weap_l96a1_fire_plr) playing cx_heron/rail
  localize WEAPON_CXHERON      "S1 Heron"
and the Heron's own assets as in cx_heron: viewmodel_cx_heron / weapon_cx_heron and their 13 camo forms, materials
mq/mtl_cx_heron(_<camo>) and mq/mtl_cx_heron_glow, their images, tracer cx_heron, effects cx_heron/flash_view and
cx_heron/flash_world, the scope picture materials.

Result: <out>/console/weapons/cx_heronpack/ (mod.ff, weapons.json, README.txt). Copy that folder to
_codxe\games\iw5\weapons\cx_heronpack on the console and name it in codxe.json "weapons_on". The build reads the
mod.ff back and writes <out>/cx_heronpack/verify.txt; it stops unless every check passes.
"""
import argparse
import csv
import importlib.util
import io
import json
import os
import re
import shutil
import struct
import sys

ROOT = os.path.dirname(os.path.abspath(__file__)).replace('\\', '/')
HERON = os.path.normpath(f'{ROOT}/../cx_heron').replace('\\', '/')   # mods/cx_heron, or source/cx_heron in the zip
if not os.path.isfile(f'{HERON}/build.py'):
    raise SystemExit(f'cx_heron not found next to this folder ({HERON}): this example uses its model and build steps')
_spec = importlib.util.spec_from_file_location('heron_build', f'{HERON}/build.py')
hb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hb)   # cx_heron's build.py: helpers and the shared model / image steps

PACK = 'cx_heronpack'
DONOR = 'iw5_l96a1_mp'                 # the stock weapon the pack weapon is copied from
NAME = 'iw5_cxheron_mp'                # the pack weapon: iw5_<name>_mp, no other "_" (CodXe weapon pack rule)
BARE = NAME[4:-3]                      # cxheron: the class script asks for "<bare>scope"
DISPLAY = 'WEAPON_CXHERON'
TITLE = 'S1 Heron'
CATEGORY = 'weapon_sniper'
ALIAS = 'weap_cxheron_fire_plr'
#         the scope model in the pack       the committed .glb (cx_heron's file name)   skeleton donor
SCOPES = [('viewmodel_cx_heron_scope', 'viewmodel_l96a1_scope_iw5', 'viewmodel_l96a1_scope_iw5'),
          ('weapon_cx_heron_scope', 'weapon_l96a1_scope_iw5', 'weapon_l96a1_scope_iw5')]
ATTACH = {'l96a1scope': f'{BARE}scope', 'l96a1scopevz': f'{BARE}scopevz'}   # stock scope -> the pack's own
BODY = hb.MODELS[:2]                   # viewmodel_cx_heron, weapon_cx_heron
NAME_RULE = re.compile(r'^iw5_[a-z0-9]+_mp$')
CATEGORIES = ('weapon_assault', 'weapon_smg', 'weapon_lmg', 'weapon_sniper', 'weapon_shotgun', 'weapon_pistol',
              'weapon_machine_pistol', 'weapon_projectile')
BS = chr(92)


def stats_row(cpg, base):
    """the donor's row of mp/statsTable.csv (code_post_gfx_mp): picture, description, attachments, stat bars"""
    path = f'{cpg}/mp/statsTable.csv'
    for r in csv.reader(open(path, encoding='latin-1')):
        if len(r) > 26 and r[4] == base:
            return r
    raise SystemExit(f'{base} not found in {path}')


def build(shared, cpg, pre_lines, pre_bad):
    CM = hb.CM
    bd = f'{hb.OUT}/{PACK}'
    item, aa = f'{bd}/item', f'{bd}/item/mod/assets'
    lines, bad = list(pre_lines), list(pre_bad)
    for d in ('model_export', 'xmodel', 'images', 'weapons', 'tracer', 'soundaliases', 'materials', 'attachment', 'fx'):
        os.makedirs(f'{aa}/{d}', exist_ok=True)
    # models: the body as in cx_heron, the scope under the pack's own names
    models = [(new, new, donor) for new, donor, *_ in BODY] + SCOPES
    for new, src, donor in models:
        shutil.copyfile(f'{shared}/blender/{src}_lod0.glb', f'{aa}/model_export/{new}_lod0.glb')
        m = json.load(open(f'{CM}/xmodel/{donor}.json', encoding='utf8'))
        m['lods'] = [{'distance': m['lods'][-1]['distance'], 'file': f'model_export/{new}_lod0.glb'}]
        if 'collLod' in m:
            m['collLod'] = 0
        hb.write(f'{aa}/xmodel/{new}.json', json.dumps(m, indent=4) + '\n')
    # images (all of cx_heron's, the scope picture too) and materials
    for n in hb.IMAGES:
        shutil.copyfile(f'{shared}/images/{n}.xbox360.img', f'{aa}/images/{n}.xbox360.img')
    stock_refs = []

    def heron_material(stock, name):
        j = json.load(open(f'{CM}/materials/{stock}.json', encoding='utf8'))
        for t in j['textures']:
            t['image'] = hb.RENAME.get(t['image'], t['image'])
            if not t['image'].startswith('cx_heron') and f'image,,{t["image"]}' not in stock_refs:
                stock_refs.append(f'image,,{t["image"]}')
        hb.write(f'{aa}/materials/{name}.json', json.dumps(j, indent=4) + '\n')
        return j
    m = heron_material(hb.MAT_DONOR, hb.MAT)
    wd0 = hb.fields(f'{CM}/weapons/{DONOR}')[1]
    camos = [wd0[f'gunModel{n}'][len(BODY[0][1]) + 1:] for n in range(2, 17) if wd0.get(f'gunModel{n}')]
    for c in camos:
        heron_material(f'{hb.MAT_DONOR}_{c}', f'{hb.MAT}_{c}')
    g = json.load(open(f'{CM}/materials/{hb.GLOW_DONOR}.json', encoding='utf8'))
    g['textures'][0]['image'] = 'cx_heron_glow_col'
    hb.write(f'{aa}/materials/{hb.GLOW}.json', json.dumps(g, indent=4) + '\n')
    zone = [f'techniqueset,,{m["techniqueSet"]}', f'techniqueset,,{g["techniqueSet"]}'] + stock_refs \
        + [f'material,{hb.MAT}', f'material,{hb.GLOW}'] + [f'material,{hb.MAT}_{c}' for c in camos]
    camo_models = {}
    for new, *_ in BODY:
        base = json.load(open(f'{aa}/xmodel/{new}.json', encoding='utf8'))
        for c in camos:
            name = f'{new}_{c}'
            hb.glb_rename_material(f'{aa}/model_export/{new}_lod0.glb', f'{aa}/model_export/{name}_lod0.glb',
                                   {hb.MAT: f'{hb.MAT}_{c}'})
            cj = dict(base)
            cj['lods'] = [dict(base['lods'][0], file=f'model_export/{name}_lod0.glb')]
            hb.write(f'{aa}/xmodel/{name}.json', json.dumps(cj, indent=4) + '\n')
            camo_models[(new, c)] = name
    zone.append('techniqueset,,2d')
    for stock, (new, img) in hb.OVERLAY.items():
        o = json.load(open(f'{CM}/materials/{stock}.json', encoding='utf8'))
        o['textures'][0]['image'] = img
        hb.write(f'{aa}/materials/{new}.json', json.dumps(o, indent=4) + '\n')
        zone.append(f'material,{new}')
    # attachments: every one the weapon names is in the zone as a file (the Linker counts one it only has by
    # reference as a scope); the two L96A1 scopes become the pack's own, the rest are unchanged stock copies
    stock_attach = wd0['attachments'].split()
    if set(ATTACH) - set(stock_attach):
        raise SystemExit(f'{DONOR} attachments changed: {stock_attach}')
    attach = [ATTACH.get(a, a) for a in stock_attach]
    scope_view, scope_world = SCOPES[0][0], SCOPES[1][0]
    for a in stock_attach:
        j = json.load(open(f'{CM}/attachment/{a}.json', encoding='utf8'))
        if a in ATTACH:
            j['viewModels'] = [scope_view if v == SCOPES[0][2] else v for v in j['viewModels']]
            j['worldModels'] = [scope_world if v == SCOPES[1][2] else v for v in j['worldModels']]
            for k, v in j['adsOverlay'].items():
                if v in hb.OVERLAY:
                    j['adsOverlay'][k] = hb.OVERLAY[v][0]
        hb.write(f'{aa}/attachment/{ATTACH.get(a, a)}.json', json.dumps(j, indent=4) + '\n')
    zone += [f'xmodel,{n}' for n, *_ in models] + [f'xmodel,{n}' for n in camo_models.values()]
    # tracer and flashes as in cx_heron
    t = open(f'{CM}/tracer/sniper', encoding='latin1').read().split(BS)
    keys, td = t[1::2], dict(zip(t[1::2], t[2::2]))
    td.update(drawInterval='1', beamWidth='40', beamLength='600')
    for i, c in enumerate(hb.HOT):
        for ch, v in zip('RGBA', c + (1.0,)):
            td[f'color{ch}{i}'] = f'{v:g}'
    hb.write(f'{aa}/tracer/{hb.TRACER}', t[0] + ''.join(BS + k + BS + td[k] for k in keys))
    zone.append(f'tracer,{hb.TRACER}')
    wt, wd = hb.fields(f'{CM}/weapons/{DONOR}')
    fx = {}
    for new, key in ((hb.FLASH_V, 'viewFlashEffect'), (hb.FLASH_W, 'worldFlashEffect')):
        j = json.load(open(f'{CM}/fx/{wd[key]}.json', encoding='utf8'))
        changed, grown = hb.tint(j)
        fx[new] = (j, changed, grown, wd[key])
        hb.write(f'{aa}/fx/{new}.json', json.dumps(j, indent=4) + '\n')
        zone.append(f'fx,{new}')
        hb.set_field(wt, key, new)
    # weapon: the L96A1 file under the new name
    slots, want = 0, {}
    for n in [''] + [str(i) for i in range(2, 17)]:
        c = camos[int(n) - 2] if n and int(n) - 2 < len(camos) else None
        for k, v in ((f'gunModel{n}', BODY[0][0]), (f'worldModel{n}', BODY[1][0])):
            if wd.get(k):
                want[k] = camo_models[(v, c)] if c else v
                slots += 1
    want.update(tracerType=hb.TRACER, viewFlashEffect=hb.FLASH_V, worldFlashEffect=hb.FLASH_W, displayName=DISPLAY,
                fireSoundPlayer=ALIAS, attachments='\n'.join(attach))
    so = wd['soundOverrides']
    if so.count(hb.MISSING_ALIAS) != 1:
        raise SystemExit('soundOverrides: the silencer line changed')
    want['soundOverrides'] = so.replace(hb.MISSING_ALIAS, hb.PRESENT_ALIAS)
    for k, v in want.items():
        hb.set_field(wt, k, v)
    open(f'{aa}/weapons/{NAME}', 'w', encoding='latin1', newline='').write(BS.join(wt))
    # sound: a new alias, the stock row of the L96A1's player fire alias, playing the Heron's loaded sound
    xma = hb.encode_xma(f'{HERON}/source/sounds/rail.wav', f'{aa}/sound/{hb.SOUND}.xma')
    hb.write(f'{aa}/soundaliases/{hb.CURVE}.vfcurve', hb.make_sound.curve_text(hb.CURVE_POINTS))
    rows = list(csv.reader(io.StringIO(open(f'{CM}/soundaliases/{wd["fireSoundPlayer"]}.csv', encoding='utf8').read())))
    row = dict(zip(rows[0], rows[1]))
    stock_flags = row['flags']
    row.update(name=ALIAS, file=hb.SOUND, secondary='', chain='', subtitle='', sequence='0',
               flags=hb.loaded_flags(row['flags']), volume_falloff_curve=hb.CURVE, speaker_map='', file_group='',
               file_exists='')
    buf = io.StringIO()
    csv.writer(buf, lineterminator='').writerow([row[h] for h in hb.make_sound.ALIAS_HEADER.split(',')])
    hb.write(f'{aa}/soundaliases/{ALIAS}.csv', hb.make_sound.ALIAS_HEADER + '\n' + buf.getvalue() + '\n')
    zone += [f'soundcurve,{hb.CURVE}', f'sound,{ALIAS}']
    zone += [f'attachment,{a}' for a in attach]
    zone.append(f'weapon,{NAME}')
    hb.str_file(f'{aa}/english/localizedstrings/mod.str', {DISPLAY: TITLE})
    zone.append(f'localize,{DISPLAY}')
    hb.write(f'{item}/mod/zone.txt', '\n'.join(zone) + '\n')
    console = f'{hb.OUT}/console/weapons/{PACK}'
    ff, out = hb.link_mod(f'{bd}/link', console, f'{item}/mod')
    lst = hb.listing(ff)
    un = hb.unlink(ff, f'{bd}/unlinked')
    # weapons.json for CodXe IW5: picture, description, attachments and stat bars of the L96A1's statsTable row
    r = stats_row(cpg, DONOR[:-3])
    entry = {'name': NAME, 'category': r[2], 'display': DISPLAY, 'image': r[6], 'description': r[7],
             'stats': [int(x) for x in r[22:27]], 'attachments': [x for x in r[11:22] if x]}
    with open(f'{console}/weapons.json', 'w', newline='\n', encoding='utf8') as f:
        json.dump({'weapons': [entry]}, f, indent=2)
        f.write('\n')
    # ---------------------------------------------------------------- read back
    need = [f'weapon, {NAME}', f'material, {hb.MAT}', f'material, {hb.GLOW}', f'tracer, {hb.TRACER}',
            f'fx, {hb.FLASH_V}', f'fx, {hb.FLASH_W}', f'sound, {ALIAS}', f'loadedsound, {hb.SOUND}',
            f'localize, {DISPLAY}'] + [f'xmodel, {n}' for n, *_ in models] + [f'image, {n}' for n in hb.IMAGES]
    need += [f'attachment, {a}' for a in attach]
    need += [f'material, {hb.MAT}_{c}' for c in camos] + [f'xmodel, {n}' for n in camo_models.values()]
    need += [f'material, {v[0]}' for v in hb.OVERLAY.values()]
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
                 f'in the zone); other weapons / models / attachments / sounds / materials / images with data in the '
                 f'zone: {extra if extra else "none"}')
    if extra:
        bad.append('stock assets copied into the zone')
    stock_names = [n for n, path in [(NAME, f'weapons/{NAME}'), (ALIAS, f'soundaliases/{ALIAS}.csv')]
                   + [(a, f'attachment/{a}.json') for a in ATTACH.values()]
                   + [(s, f'xmodel/{s}.json') for s, *_ in SCOPES] if os.path.exists(f'{CM}/{path}')]
    strdir = f'{CM}/english/localizedstrings'
    if any(re.search(rf'REFERENCE\s+{DISPLAY}\s', open(f'{strdir}/{f}', encoding='latin-1').read())
           for f in (os.listdir(strdir) if os.path.isdir(strdir) else [])):
        stock_names.append(DISPLAY)
    lines.append(f'new weapon, model and alias names that common_mp already has: {stock_names if stock_names else "none"} '
                 f'(the L118A and its scope stay stock)')
    if stock_names:
        bad.append('a stock name is replaced')
    import numpy as np
    for new, _, donor in models:
        xm = f'{un}/xmodel/{new}.xbox360.xmodel'
        rec = open(xm, 'rb').read() if os.path.exists(xm) else b''
        mem = struct.unpack_from('>I', rec, 284)[0] if len(rec) > 288 else 0
        info = hb.chk.surface_info(xm) if rec else []
        sf = f'{un}/xmodelsurfs/{new}_lod0.xbox360.xmodelsurfs'
        good = os.path.exists(sf) and hb.chk.surfaces_ok(sf)
        rr = hb.subprocess.run([sys.executable, '-I', f'{hb.SRC}/compare_skel.py', f'{CM}/model_export/{donor}_lod0.glb',
                                f'{un}/model_export/{new}_lod0.glb'], stdout=hb.subprocess.PIPE,
                               stderr=hb.subprocess.STDOUT, text=True)
        lines.append(f'{new}: memUsage {mem}, surface info {info}, surfaces '
                     f'{"as stock (normals, tangents, winding)" if good else "NOT AS STOCK"}, skeleton against {donor}: '
                     f'{rr.stdout.strip().splitlines()[-1]}')
        if not mem or not info or not all(v > 0 for v in info) or not good or rr.returncode:
            bad.append(new)
    # the scope models hold the same mesh as cx_heron's scope (the committed .glb); the zone stores positions packed,
    # so each read-back vertex is matched to the nearest input vertex within 0.002 inch
    for new, src, _ in SCOPES:
        a = hb.positions(f'{un}/model_export/{new}_lod0.glb')
        b = hb.positions(f'{shared}/blender/{src}_lod0.glb')
        far = 0
        if a.shape == b.shape:
            for chunk in range(0, len(a), 256):
                d = np.abs(a[chunk:chunk + 256, None, :] - b[None, :, :]).max(2).min(1)
                far += int((d > 0.002).sum())
        same = a.shape == b.shape and not far
        lines.append(f'{new}: {len(a)} vertices, each within 0.002 of a vertex of the Heron scope {src}: '
                     f'{"yes" if same else "NO"}')
        if not same:
            bad.append(f'{new} mesh')
    for name, stock in [(hb.MAT, hb.MAT_DONOR), (hb.GLOW, None)] + [(f'{hb.MAT}_{c}', f'{hb.MAT_DONOR}_{c}')
                                                                   for c in camos]:
        p = f'{un}/materials/{name}.json'
        mm = json.load(open(p, encoding='utf8')) if os.path.exists(p) else {}
        got = [x['image'] for x in mm.get('textures', [])]
        if stock:
            sj = json.load(open(f'{CM}/materials/{stock}.json', encoding='utf8'))
            exp = [hb.RENAME.get(x['image'], x['image']) for x in sj['textures']]
            ok = got == exp and mm.get('techniqueSet') == sj['techniqueSet'] and mm.get('constants') == sj['constants']
        else:
            ok = got == ['cx_heron_glow_col']
        if name in (hb.MAT, hb.GLOW) or not ok:
            lines.append(f'material {name}: technique {mm.get("techniqueSet")}, images {got}: {"ok" if ok else "WRONG"}')
        if not ok:
            bad.append(name)
    camo_ok = [c for c in camos if f'{hb.MAT}_{c}' not in bad]
    lines.append(f'camo materials read back as the stock L96A1 camo materials with the Heron images: '
                 f'{len(camo_ok)} of {len(camos)} ({", ".join(camos)})')
    wrong = []
    for (new, c), name in camo_models.items():
        p1 = f'{un}/model_export/{name}_lod0.glb'
        g1, b1 = hb.glb(p1) if os.path.exists(p1) else ({}, b'')
        g0, b0 = hb.glb(f'{un}/model_export/{new}_lod0.glb')
        mats = [x.get('name') for x in g1.get('materials', [])]
        if b1 != b0 or f'{hb.MAT}_{c}' not in mats or hb.MAT in mats:
            wrong.append(name)
    lines.append(f'camo models: {len(camo_models) - len(wrong)} of {len(camo_models)} read back with the base model '
                 f'mesh and their camo material{"" if not wrong else "; WRONG: " + ", ".join(wrong)}')
    bad += wrong
    # images: size, levels, every level like level 0, and the read-back texels equal to the converter input
    for n, (sem, fmt, size, two_d) in hb.IMAGES.items():
        p = f'{un}/images/{n}.dds'
        gi = hb.dds_info(p) if os.path.exists(p) else None
        src = f'{shared}/images/{n}.dds'
        def texels(path):   # the data after the DDS header (148 bytes with the DX10 extension, else 128)
            raw = open(path, 'rb').read()
            return raw[148 if raw[84:88] == b'DX10' else 128:]
        same = gi is not None and texels(p) == texels(src)
        ok = bool(gi) and gi['w'] == size and (two_d or hb.chk.mips_ok(hb.chk.mips(p)))
        lines.append(f'image {n} read back: ' + (f'{gi["w"]}x{gi["h"]} {gi["fourcc"]} {gi["mips"]} level(s), every '
                                                 f'level byte-equal to the texconv output: {"yes" if same else "NO"}; '
                                                 f'{"ok" if ok else "WRONG"}' if gi else 'MISSING'))
        if not ok or not same:
            bad.append(n)
    # weapon: name, fields against the stock L96A1
    p = f'{un}/weapons/{NAME}'
    gw = hb.fields(p)[1] if os.path.exists(p) else {}
    differ = sorted(k for k in set(wd) | set(gw) if gw.get(k) != wd.get(k))
    ok = bool(gw) and set(differ) == set(want) and all(gw.get(k) == v for k, v in want.items())
    stat_keys = ['damage', 'minDamage', 'maxDamageRange', 'minDamageRange', 'fireTime', 'reloadTime',
                 'reloadEmptyTime', 'adsTransInTime', 'moveSpeedScale', 'startAmmo', 'clipSize', 'maxAmmo']
    lines.append(f'weapon {NAME}: read back under that name: {"yes" if gw else "NO"}; name rule iw5_<name>_mp: '
                 f'{"yes" if NAME_RULE.match(NAME) else "NO"}; {slots} model slots on the Heron (plain + {len(camos)} '
                 f'camos); fields that differ from {DONOR}: {len(differ)} (expected {len(want)}: '
                 f'{", ".join(sorted(want))}): {"yes" if ok else "NO " + str(sorted(set(differ) ^ set(want)))}')
    lines.append(f'weapon {NAME}: stats as {DONOR}: ' + ', '.join(f'{k} {gw.get(k)}' for k in stat_keys if k in wd)
                 + f'; animOverrides / fxOverrides as stock: '
                 f'{"yes" if gw.get("animOverrides") == wd["animOverrides"] and gw.get("fxOverrides") == wd["fxOverrides"] else "NO"}'
                 f'; attachments {gw.get("attachments", "").split()}; kill and HUD icon {gw.get("killIcon")} / '
                 f'{gw.get("hudIcon")}')
    if not ok or not NAME_RULE.match(NAME) or os.path.exists(f'{CM}/weapons/{NAME}'):
        bad.append('weapon')
    _, gt = hb.fields(f'{un}/tracer/{hb.TRACER}') if os.path.exists(f'{un}/tracer/{hb.TRACER}') else ([], {})
    ok = bool(gt) and all(abs(float(gt[k]) - float(v)) < 1e-4 for k, v in td.items() if k != 'material')
    lines.append(f'tracer {hb.TRACER}: width {td["beamWidth"]}, length {td["beamLength"]}, every shot, red: '
                 f'{"read back" if ok else "WRONG"}')
    if not ok:
        bad.append('tracer')
    for new, (j, changed, grown, stock) in fx.items():
        p = f'{un}/fx/{new}.json'
        gj = json.load(open(p, encoding='utf8')) if os.path.exists(p) else {}
        ok = bool(gj) and hb.colours(gj) == hb.colours(j)
        lines.append(f'fx {new}: {stock} with {changed} element(s) red, {grown} glow sprite(s) 1.8x: '
                     f'{"read back" if ok else "WRONG"}')
        if not ok:
            bad.append(new)
    p = f'{un}/soundaliases/{ALIAS}.csv'
    rows = list(csv.reader(io.StringIO(open(p, encoding='utf8').read()))) if os.path.exists(p) else []
    gr = dict(zip(rows[0], rows[1])) if len(rows) == 2 else {}
    ok = gr.get('name') == ALIAS and gr.get('file') == hb.SOUND and (int(gr.get('flags', '0'), 16) & 0x180) == 0x80 \
        and (int(gr.get('flags', '0'), 16) & 1) == (int(stock_flags, 16) & 1)
    lines.append(f'alias {ALIAS}: file {gr.get("file")}, flags {gr.get("flags")} (loaded), {xma} B xma: '
                 f'{"read back" if ok else "WRONG"}')
    if not ok:
        bad.append('alias')
    sd = f'{un}/english/localizedstrings'
    text = ''.join(open(f'{sd}/{f}', encoding='utf8', errors='replace').read()
                   for f in (os.listdir(sd) if os.path.isdir(sd) else []))
    ok = f'REFERENCE           {DISPLAY}' in text and f'"{TITLE}"' in text
    lines.append(f'localize {DISPLAY}: "{TITLE}": {"read back" if ok else "WRONG"}')
    if not ok:
        bad.append('localize')
    same_as_stock = []
    for a in stock_attach:
        p = f'{un}/attachment/{ATTACH.get(a, a)}.json'
        gj = json.load(open(p, encoding='utf8')) if os.path.exists(p) else {}
        st = json.load(open(f'{CM}/attachment/{a}.json', encoding='utf8'))
        if a in ATTACH:
            ov = gj.get('adsOverlay', {})
            rest = {k: v for k, v in gj.items() if k not in ('adsOverlay', 'viewModels', 'worldModels')} == \
                {k: v for k, v in st.items() if k not in ('adsOverlay', 'viewModels', 'worldModels')}
            ok = ov.get('shader') == 'cx_heron_scope_overlay' and ov.get('shaderLowRes') == \
                'cx_heron_scope_overlay_low_res' and rest and set(gj.get('viewModels', [])) == {scope_view} \
                and set(gj.get('worldModels', [])) == {scope_world}
            lines.append(f'attachment {ATTACH[a]} (from {a}): models {sorted(set(gj.get("viewModels", [])))} / '
                         f'{sorted(set(gj.get("worldModels", [])))}, scope picture {ov.get("shader")} / '
                         f'{ov.get("shaderLowRes")}, everything else as stock: {"yes" if ok else "NO"}')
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
    # weapons.json against the CodXe IW5 rules (docs: Weapon packs)
    j = json.load(open(f'{console}/weapons.json', encoding='utf8'))
    e = j['weapons'][0]
    ok = len(j['weapons']) == 1 and e['name'] == NAME and NAME_RULE.match(e['name']) and e['category'] == CATEGORY \
        and e['category'] in CATEGORIES and e['display'] == DISPLAY and len(e['stats']) == 5 \
        and all(0 <= v <= 100 for v in e['stats']) and len(e['attachments']) <= 11 \
        and f'material, {e["image"]}' not in lst
    lines.append(f'weapons.json: {json.dumps(e)}: {"ok" if ok else "WRONG"} (picture {e["image"]} is the stock '
                 f'L118A picture, by name)')
    if not ok:
        bad.append('weapons.json')
    lines.append(f'mod.ff {os.path.getsize(ff)} B sha256 {hb.sha256(ff)}; CodXe IW5 reserves twice that, '
                 f'{2 * os.path.getsize(ff) // 1024} KB of zone memory, at the first load')
    lines.append('VERIFY ' + ('OK' if not bad else 'FAILED: ' + ', '.join(bad[:12])))
    hb.write(f'{bd}/verify.txt', '\n'.join(lines) + '\n')
    shutil.copyfile(f'{ROOT}/README.txt', f'{console}/README.txt')
    print(f'--- {PACK}\n  ' + '\n  '.join(lines))
    return not bad


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--oat', required=True)
    p.add_argument('--dump', required=True)
    p.add_argument('--zones', required=True)
    p.add_argument('--from-blend', action='store_true')
    p.add_argument('--blender', default='blender')
    p.add_argument('--texconv', default='texconv')
    p.add_argument('--xma2encode')
    p.add_argument('--out', default=f'{ROOT}/build')
    a = p.parse_args()
    hb.MODE = 'blend' if a.from_blend else 'repo'
    hb.OAT = os.path.abspath(a.oat).replace('\\', '/')
    for exe in ('Linker.exe', 'Unlinker.exe', 'XenonImageConverter.exe'):
        if not os.path.isfile(f'{hb.OAT}/{exe}'):
            raise SystemExit(f'{exe} not found in {hb.OAT}: give --oat the OpenAssetTools IW5 Xbox folder')
    hb.CONV = f'{hb.OAT}/XenonImageConverter.exe'
    hb.CM = os.path.abspath(a.dump).replace('\\', '/')
    if not os.path.isfile(f'{hb.CM}/weapons/{DONOR}'):
        raise SystemExit(f'{hb.CM}/weapons/{DONOR} not found: give --dump the unpacked common_mp folder')
    hb.ZONES = os.path.abspath(a.zones).replace('\\', '/')
    for z in ('code_post_gfx_mp.ff', 'common_mp.ff'):
        if not os.path.isfile(f'{hb.ZONES}/{z}'):
            raise SystemExit(f'{z} not found in {hb.ZONES}: give --zones the folder with your console\'s zone files')
    if a.from_blend:
        hb.BLENDER = hb.tool(a.blender, 'Blender', 'give --blender <blender.exe> (Blender 4.5), needed for --from-blend')
    hb.TEXCONV = hb.tool(a.texconv, 'texconv', 'give --texconv <texconv.exe> (DirectXTex, '
                                               'github.com/microsoft/DirectXTex)')
    hb.chk.TEXCONV = hb.TEXCONV
    if a.xma2encode:
        hb.XMA2ENCODE = hb.tool(a.xma2encode, 'xma2encode', 'give the xma2encode.exe of the Xbox 360 SDK, or leave '
                                                            '--xma2encode out to use the ready rail.xma')
    elif not os.path.isfile(f'{HERON}/source/sounds/rail.xma'):
        raise SystemExit('cx_heron/source/sounds/rail.xma is missing: give --xma2encode')
    hb.OUT = os.path.abspath(a.out).replace('\\', '/')
    os.makedirs(hb.OUT, exist_ok=True)
    for d in ('shared', PACK, 'console', 'camo', 'stock'):
        if os.path.exists(f'{hb.OUT}/{d}'):
            hb.fresh(f'{hb.OUT}/{d}')
    shared = f'{hb.OUT}/shared'
    os.makedirs(shared, exist_ok=True)   # fresh() left it empty
    # the statsTable (picture, description, attachments, stat bars) from your code_post_gfx_mp
    cpg = hb.unlink(f'{hb.ZONES}/code_post_gfx_mp.ff', f'{hb.OUT}/stock/code_post_gfx_mp')
    l1, b1 = (hb.models_from_blend if a.from_blend else hb.models_from_repo)(shared)
    hb.TEXDIR = f'{hb.MODEL}/textures'
    l3, b3 = hb.check_models(shared)
    l2, b2 = hb.images(shared)
    os.makedirs(f'{hb.OUT}/camo', exist_ok=True)
    out = hb.run([sys.executable, '-I', f'{hb.SRC}/camo_preview.py', '--dump', hb.CM, '--heron',
                  f'{shared}/whole/viewmodel_cx_heron_lod0.glb', '--textures', hb.TEXDIR, '--out',
                  f'{hb.OUT}/camo/camo_sheet.png', '--json', f'{hb.OUT}/camo/camo_sheet.json'])
    hb.write(f'{hb.OUT}/camo/camo_preview.log', out)
    l4 = [f'camo sheet: {l}' for l in out.strip().splitlines()]
    b4 = ['camo sheet flags'] if not out.strip().endswith('flags: 0') else []
    if not build(shared, cpg, l1 + l3 + l2 + l4, b1 + b3 + b2 + b4):
        sys.exit(1)
    print('ALL VERIFY OK')


if __name__ == '__main__':
    main()
