"""Rebinds the meshes of a weapon model from another game onto the skeleton of a stock MW3 weapon (the donor) and
writes a .glb that the OAT Linker builds into an xmodel.

Why: MW3's weapon animations move the donor's bones (j_gun, tag_clip, j_bolt ...). A new mesh that sits on the
donor's skeleton, with every vertex bound to the right donor bone, plays the donor's reload, fire and sprint
animations as they are.

What it does, from a job file (JSON, below):
  - the output keeps the donor's bones exactly (names, hierarchy, local transforms), except the tags listed in "tags"
    (tag_flash, tag_brass), which move to the source model's own tag positions, and the tags in "tag_positions",
    which move to the positions given (game units);
  - every vertex of a part is bound with weight 1 to one donor bone ("bone"): the body to j_gun or tag_weapon, the
    magazine to tag_clip; a skinned source can use "bone_map" to send vertices of its own bones to donor bones;
  - each part is first moved by its "attach" offset, then the whole model by "offset", so the grip, magazine and
    sights sit where the donor's do (game units: x forward, y left, z up);
  - source materials are renamed by regular expressions ("materials", first match wins); surfaces whose material
    matches "drop" are left out (decals, loose bullets); a material that matches neither stops the tool, so nothing
    is converted silently; surfaces that end up with the same new material are merged into one surface;
  - the node layout is the one the IW5 Xbox Unlinker writes: bones first, then one node per surface ("surf<n>"),
    then "<name>_skel" as the scene root.

Job file (paths relative to the job file):
{
  "name": "my_gun_view_lod0",
  "donor": "dump/model_export/viewmodel_acr_lod0.glb",     a stock weapon model from your own Unlinker dump
  "out": "my_gun/assets/model_export/my_gun_view_lod0.glb",
  "offset": [0.0, 0.0, 0.0],
  "materials": [["body_.*", "mtl_my_gun_body"], ["mag_.*", "mtl_my_gun_mag"]],
  "drop": "decal_.*",
  "parts": [
    {"file": "source/my_gun_body.gltf", "bone": "j_gun"},
    {"file": "source/my_gun_mag.gltf", "bone": "tag_clip", "attach": [2.0, 0.0, -1.5]}
  ],
  "tags": {"tag_flash": {"file": "source/my_gun_body.gltf"}},
  "preview": "my_gun/preview_view_lod0.png"
}
Optional per part: "drop_bones" (source bones whose triangles are left out), "bone_map" ({source bone: donor bone}).
"tags" entries may give "node" when the source names the tag differently. "preview" draws a side view (donor in
grey, new mesh outlined) and needs Pillow.

Usage:
    python rebind_weapon.py <job.json>        prints a report (surfaces, vertices per bone, moved tags)
    python rebind_weapon.py --self-test       builds a tiny donor and source model and checks the result

Source models: .glb or .gltf as OAT's Unlinker exports them from another game, or as Blender exports them (glTF
2.0, +Y up). Needs numpy (and Pillow for the preview).
"""
import json
import os
import re
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'lib'))
import gltfio  # noqa: E402


def bone_world_game(j, gm, name):
    i = gltfio.node_by_name(j, name)
    if i is None:
        raise SystemExit(f'no node {name}')
    return gltfio.gltf_to_game(gm[i][:3, 3])


def load_part(part, matmap, drop):
    """Returns {new material: pieces (positions game, normals gltf, uvs, triangles, bone)} for one source file,
    the dropped materials, and the file's json and matrices."""
    j, buf = gltfio.load(part['file'])
    gm, _ = gltfio.global_matrices(j)
    attach = np.array(part.get('attach', [0, 0, 0]), dtype=np.float64)
    out = {}
    dropped = []
    for ni, node in enumerate(j['nodes']):
        if 'mesh' not in node:
            continue
        # skinned meshes are in model space already; a plain mesh node is placed by its own transform
        m = np.eye(4) if 'skin' in node else gm[ni]
        for pr in j['meshes'][node['mesh']]['primitives']:
            mat = j['materials'][pr['material']]['name']
            if re.fullmatch(drop, mat):
                dropped.append(mat)
                continue
            target = next((new for rx, new in matmap if re.fullmatch(rx, mat)), None)
            if target is None:
                raise SystemExit(f'{part["file"]}: material {mat} is neither mapped nor dropped')
            idx = gltfio.accessor(j, buf, pr['indices']).astype(np.int64)
            if part.get('drop_bones') and 'skin' in node:
                # leave out triangles bound to source bones the donor has no use for (a spare magazine on tag_clip1)
                sj = j['skins'][node['skin']]['joints']
                jn = np.array([j['nodes'][k]['name'] in part['drop_bones'] for k in sj])
                jo = gltfio.accessor(j, buf, pr['attributes']['JOINTS_0'])
                wt = gltfio.accessor(j, buf, pr['attributes']['WEIGHTS_0'])
                bad = jn[jo[np.arange(len(jo)), wt.argmax(1)]]
                t3 = idx.reshape(-1, 3)
                keep = ~bad[t3].any(1)
                if not keep.any():
                    dropped.append(mat + ' (dropped bones)')
                    continue
                idx = t3[keep].reshape(-1)
            used, tri = np.unique(idx, return_inverse=True)
            bone = part['bone']
            if part.get('bone_map') and 'skin' in node:
                # source bones the donor animates the same way (tag_clip, j_bolt, j_cylinder...): the vertex follows the
                # donor bone of the first mapped name on its source bone chain (itself, then its parents)
                sj = j['skins'][node['skin']]['joints']
                jo = gltfio.accessor(j, buf, pr['attributes']['JOINTS_0'])[used]
                wt = gltfio.accessor(j, buf, pr['attributes']['WEIGHTS_0'])[used]
                tb = [sj[k] for k in jo[np.arange(len(jo)), wt.argmax(1)]]
                parents = gltfio.global_matrices(j)[1]
                cache = {}

                def mapped(k):
                    if k not in cache:
                        c, out = k, part['bone']
                        while c is not None:
                            nm = j['nodes'][c].get('name', '')
                            if nm in part['bone_map']:
                                out = part['bone_map'][nm]
                                break
                            c = parents.get(c)
                        cache[k] = out
                    return cache[k]
                bone = np.array([mapped(k) for k in tb], dtype=object)
            pos = gltfio.accessor(j, buf, pr['attributes']['POSITION'])[used].astype(np.float64)
            nrm = gltfio.accessor(j, buf, pr['attributes']['NORMAL'])[used].astype(np.float64)
            uv = gltfio.accessor(j, buf, pr['attributes']['TEXCOORD_0'])[used].astype(np.float64)
            pos = (m[:3, :3] @ pos.T).T + m[:3, 3]
            nrm = (m[:3, :3] @ nrm.T).T
            game = gltfio.gltf_to_game(pos) + attach
            lst = out.setdefault(target, [])
            lst.append((game, nrm, uv, tri.reshape(-1, 3), bone))
    return out, dropped, j, gm


def rebind(job):
    dj, dbuf = gltfio.load(job['donor'])
    dgm, dparent = gltfio.global_matrices(dj)
    joints = dj['skins'][0]['joints']
    bone_names = [dj['nodes'][k]['name'] for k in joints]
    offset = np.array(job.get('offset', [0, 0, 0]), dtype=np.float64)
    matmap = job['materials']
    drop = job.get('drop', '(?!)')

    surfaces = {}  # new material -> list of pieces
    dropped_all = []
    srcfiles = {}
    for part in job['parts']:
        pieces, dropped, pj, pgm = load_part(part, matmap, drop)
        dropped_all += dropped
        srcfiles[part['file']] = (pj, pgm, np.array(part.get('attach', [0, 0, 0]), dtype=np.float64))
        for mat, lst in pieces.items():
            surfaces.setdefault(mat, []).extend(lst)

    # nodes: donor bones in skin order (their indices stay 0..n-1 when the skin lists them first, as exported)
    if joints != list(range(len(joints))):
        raise SystemExit('donor skin joints are not nodes 0..n-1')
    nodes = []
    for k in joints:
        n = {key: v for key, v in dj['nodes'][k].items() if key in ('name', 'translation', 'rotation', 'children')}
        nodes.append(n)
    moved = {}
    for tag, src in job.get('tags', {}).items():
        ti = bone_names.index(tag)
        pj, pgm, attach = srcfiles[src['file']]
        want_game = bone_world_game(pj, pgm, src.get('node', tag)) + attach + offset
        # local translation = parent^-1 * wanted position (in glTF space)
        parent_m = dgm[dparent[joints[ti]]]
        want = np.append(gltfio.game_to_gltf(want_game), 1.0)
        local = np.linalg.inv(parent_m) @ want
        old = nodes[ti].get('translation', [0, 0, 0])
        nodes[ti]['translation'] = [float(x) for x in local[:3]]
        moved[tag] = (old, nodes[ti]['translation'])

    # attachment tags (tag_red_dot, tag_silencer, tag_m320...) set to given final positions (game units, after the
    # offset); the bone keeps its rotation and parent
    for tag, want_game in job.get('tag_positions', {}).items():
        if tag not in bone_names:
            continue
        ti = bone_names.index(tag)
        tmp = {'nodes': [dict(n) for n in nodes]}
        cur_gm, cur_parent = gltfio.global_matrices(tmp)
        parent_m = cur_gm[cur_parent[ti]] if cur_parent.get(ti) is not None else np.eye(4)
        want = np.append(gltfio.game_to_gltf(np.array(want_game, dtype=np.float64)), 1.0)
        local = np.linalg.inv(parent_m) @ want
        old = nodes[ti].get('translation', [0, 0, 0])
        nodes[ti]['translation'] = [float(x) for x in local[:3]]
        moved[tag] = (old, nodes[ti]['translation'])

    # global matrices of the output skeleton, for the inverse bind matrices
    tmp = {'nodes': [dict(n) for n in nodes]}
    ogm, _ = gltfio.global_matrices(tmp)
    ibm = np.stack([np.linalg.inv(ogm[i]).T.reshape(16) for i in range(len(nodes))]).astype(np.float32)

    w = gltfio.Writer()
    meshes, materials, surf_nodes = [], [], []
    stats = {}
    for mat, pieces in surfaces.items():
        P, N, U, T, B = [], [], [], [], []
        base = 0
        for game, nrm, uv, tri, bone in pieces:
            g = game + offset
            P.append(gltfio.game_to_gltf(g)); N.append(nrm); U.append(uv); T.append(tri + base)
            if isinstance(bone, np.ndarray):
                B.append(np.array([bone_names.index(b) for b in bone]))
            else:
                B.append(np.full(len(g), bone_names.index(bone)))
            base += len(g)
        P, N, U, T, B = (np.concatenate(x) for x in (P, N, U, T, B))
        if base > 65535:
            raise SystemExit(f'{mat}: {base} vertices, more than a surface can hold')
        nl = np.linalg.norm(N, axis=1, keepdims=True)
        N = N / np.where(nl > 0, nl, 1)
        J = np.zeros((base, 4), np.uint8); J[:, 0] = B
        W = np.zeros((base, 4), np.float32); W[:, 0] = 1
        prim = {'attributes': {'POSITION': w.add(P, 5126, 'VEC3', 34962, minmax=True),
                               'NORMAL': w.add(N, 5126, 'VEC3', 34962),
                               'TEXCOORD_0': w.add(U, 5126, 'VEC2', 34962),
                               'JOINTS_0': w.add(J, 5121, 'VEC4', 34962),
                               'WEIGHTS_0': w.add(W, 5126, 'VEC4', 34962)},
                'indices': w.add(T.reshape(-1), 5123, 'SCALAR', 34963), 'material': len(materials), 'mode': 4}
        materials.append({'name': mat})
        meshes.append({'primitives': [prim]})
        surf_nodes.append(len(nodes) + len(surf_nodes))
        g = gltfio.gltf_to_game(P)
        stats[mat] = {'vertices': int(base), 'triangles': int(len(T)), 'min': g.min(0).round(3).tolist(),
                      'max': g.max(0).round(3).tolist(),
                      'bones': {bone_names[b]: int((B == b).sum()) for b in np.unique(B)}}
    ibm_acc = w.add(ibm, 5126, 'MAT4')
    for i, _ in enumerate(meshes):
        nodes.append({'name': f'surf{i}', 'skin': 0, 'mesh': i})
    nodes.append({'name': job['name'] + '_skel', 'children': surf_nodes + [joints[0]]})
    out = {'asset': {'version': '2.0', 'generator': 'rebind_weapon.py'}, 'scene': 0,
           'scenes': [{'nodes': [len(nodes) - 1]}], 'nodes': nodes, 'meshes': meshes, 'materials': materials,
           'skins': [{'inverseBindMatrices': ibm_acc, 'skeleton': joints[0], 'joints': joints}]}
    w.write(job['out'], out)
    report = {'out': job['out'], 'offset': offset.tolist(), 'surfaces': stats,
              'dropped_materials': sorted(set(dropped_all)),
              'moved_tags': {k: {'donor': [round(x, 3) for x in v[0]], 'new': [round(x, 3) for x in v[1]]}
                             for k, v in moved.items()}}
    if job.get('preview'):
        preview(dj, dbuf, surfaces, offset, job['preview'], nodes, bone_names, job.get('title', ''))
    return report


def preview(dj, dbuf, surfaces, offset, path, nodes, bone_names, title=''):
    """Side view (x right, z up): donor in grey, new model outlined in red, bone positions as dots."""
    from PIL import Image, ImageDraw
    W, H = 1000, 460
    pts = [gltfio.gltf_to_game(gltfio.accessor(dj, dbuf, pr['attributes']['POSITION']))
           for m in dj['meshes'] for pr in m['primitives']]
    pts += [game + offset for pieces in surfaces.values() for game, *_r in pieces]
    allp = np.concatenate(pts)
    lo, hi = allp.min(0), allp.max(0)
    S = min(14.0, (W - 40) / max(hi[0] - lo[0], 1e-3), (H - 60) / max(hi[2] - lo[2], 1e-3))
    cx, cz = (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2
    img = Image.new('RGB', (W, H), 'white')
    d = ImageDraw.Draw(img)

    def px(p):
        return (W / 2 + (p[0] - cx) * S, H / 2 + 20 - (p[2] - cz) * S)

    o = px([0, 0, 0])
    d.line([(o[0], 30), (o[0], H)], fill=(235, 235, 235))
    d.line([(0, o[1]), (W, o[1])], fill=(235, 235, 235))

    for m in dj['meshes']:
        for pr in m['primitives']:
            pos = gltfio.gltf_to_game(gltfio.accessor(dj, dbuf, pr['attributes']['POSITION']))
            for t in gltfio.accessor(dj, dbuf, pr['indices']).reshape(-1, 3):
                d.polygon([px(pos[k]) for k in t], fill=(200, 200, 200))
    for pieces in surfaces.values():
        for game, _n, _u, tri, bone in pieces:
            g = game + offset
            for t in tri:
                b = bone[t[0]] if isinstance(bone, np.ndarray) else bone
                col = (0, 90, 255) if b == 'tag_clip' else ((0, 170, 170) if b != bone_names[0] and b not in ('j_gun', 'tag_weapon') else (220, 0, 0))
                d.polygon([px(g[k]) for k in t], outline=col)
    gm, _ = gltfio.global_matrices({'nodes': nodes})
    for i, name in enumerate(bone_names):
        if name.startswith(('tag_flash', 'tag_brass', 'tag_clip', 'j_gun', 'tag_weapon', 'j_reload', 'tag_sight_on')):
            p = px(gltfio.gltf_to_game(gm[i][:3, 3]))
            d.ellipse([p[0] - 4, p[1] - 4, p[0] + 4, p[1] + 4], fill=(0, 160, 0))
            d.text((p[0] + 5, p[1] - 12), name, fill=(0, 100, 0))
    d.text((5, 5), '%s   grey: donor   red: new body   blue: new magazine (tag_clip)   cyan: other mapped bones   green: bones (1 unit = %.1f px)' % (title, S), fill='black')
    img.save(path)


def resolve(job, base):
    """Paths in the job are relative to the job file."""
    def rel(p):
        return p if os.path.isabs(p) else os.path.normpath(os.path.join(base, p))
    job = json.loads(json.dumps(job))
    for k in ('donor', 'out', 'preview'):
        if job.get(k):
            job[k] = rel(job[k])
    for part in job['parts']:
        part['file'] = rel(part['file'])
    for t in job.get('tags', {}).values():
        t['file'] = rel(t['file'])
    os.makedirs(os.path.dirname(job['out']), exist_ok=True)
    return job


# ---------------------------------------------------------------- self-test

def _write_model(path, nodes, prims, skin_joints=None):
    """prims: [(material, positions gltf, triangles, joints or None)]"""
    w = gltfio.Writer()
    meshes, materials = [], []
    for mat, pos, tri, jnt in prims:
        pos = np.asarray(pos, np.float32)
        nrm = np.tile(np.array([0, 1.0, 0], np.float32), (len(pos), 1))
        uv = np.zeros((len(pos), 2), np.float32)
        attr = {'POSITION': w.add(pos, 5126, 'VEC3', 34962, minmax=True), 'NORMAL': w.add(nrm, 5126, 'VEC3', 34962),
                'TEXCOORD_0': w.add(uv, 5126, 'VEC2', 34962)}
        if jnt is not None:
            J = np.zeros((len(pos), 4), np.uint8)
            J[:, 0] = jnt
            Wt = np.zeros((len(pos), 4), np.float32)
            Wt[:, 0] = 1
            attr['JOINTS_0'] = w.add(J, 5121, 'VEC4', 34962)
            attr['WEIGHTS_0'] = w.add(Wt, 5126, 'VEC4', 34962)
        meshes.append({'primitives': [{'attributes': attr, 'material': len(materials),
                                       'indices': w.add(np.asarray(tri, np.uint16).reshape(-1), 5123, 'SCALAR', 34963)}]})
        materials.append({'name': mat})
    j = {'asset': {'version': '2.0'}, 'scene': 0, 'nodes': nodes, 'meshes': meshes, 'materials': materials}
    if skin_joints is not None:
        tmp = {'nodes': nodes}
        gm, _ = gltfio.global_matrices(tmp)
        ibm = np.stack([np.linalg.inv(gm[k]).T.reshape(16) for k in skin_joints]).astype(np.float32)
        j['skins'] = [{'inverseBindMatrices': w.add(ibm, 5126, 'MAT4'), 'joints': skin_joints}]
    j['scenes'] = [{'nodes': [len(nodes) - 1]}]
    w.write(path, j)


def self_test():
    box = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], np.float64)
    quad = [[0, 1, 2], [0, 2, 3]]
    rx = [-0.70710678, 0, 0, 0.70710678]  # -90 degrees about x: game z up -> glTF y up
    with tempfile.TemporaryDirectory() as d:
        # donor: tag_origin -> j_gun -> tag_clip, tag_flash; one quad on j_gun
        dn = [{'name': 'tag_origin', 'rotation': rx, 'children': [1]},
              {'name': 'j_gun', 'children': [2, 3]},
              {'name': 'tag_clip', 'translation': [2.0, -1.0, 0.0]},
              {'name': 'tag_flash', 'translation': [10.0, 1.0, 0.0]},
              {'name': 'surf0', 'mesh': 0, 'skin': 0},
              {'name': 'donor_skel', 'children': [4, 0]}]
        _write_model(os.path.join(d, 'donor.glb'), dn,
                     [('stock_mtl', gltfio.game_to_gltf(box * 3), quad, 1)], skin_joints=[0, 1, 2, 3])
        # source body: a body quad, a decal quad and a tag_flash node; source magazine: one quad
        game_flash = np.array([14.0, 0.0, 2.0])
        sb = [{'name': 'body_mesh', 'mesh': 0}, {'name': 'decal_mesh', 'mesh': 1},
              {'name': 'tag_flash', 'translation': gltfio.game_to_gltf(game_flash).tolist()},
              {'name': 'root', 'children': [0, 1, 2]}]
        _write_model(os.path.join(d, 'body.glb'), sb, [('body_metal', gltfio.game_to_gltf(box * 8), quad, None),
                                                       ('decal_logo', gltfio.game_to_gltf(box), quad, None)])
        sm = [{'name': 'mag_mesh', 'mesh': 0}, {'name': 'root', 'children': [0]}]
        _write_model(os.path.join(d, 'mag.glb'), sm, [('mag_plastic', gltfio.game_to_gltf(box * 2), quad, None)])
        job = {'name': 'test_gun', 'donor': 'donor.glb', 'out': 'out/test_gun.glb', 'offset': [0.5, 0.0, -0.25],
               'materials': [['body_.*', 'mtl_test_body'], ['mag_.*', 'mtl_test_mag']], 'drop': 'decal_.*',
               'parts': [{'file': 'body.glb', 'bone': 'j_gun'},
                         {'file': 'mag.glb', 'bone': 'tag_clip', 'attach': [2.0, 0.0, -1.5]}],
               'tags': {'tag_flash': {'file': 'body.glb'}}}
        json.dump(job, open(os.path.join(d, 'job.json'), 'w'))
        rep = rebind(resolve(job, d))
        oj, obuf = gltfio.load(os.path.join(d, 'out', 'test_gun.glb'))
        joints = oj['skins'][0]['joints']
        names = [oj['nodes'][k]['name'] for k in joints]
        assert names == ['tag_origin', 'j_gun', 'tag_clip', 'tag_flash'], names
        assert oj['nodes'][2]['translation'] == [2.0, -1.0, 0.0], 'tag_clip must keep the donor position'
        gm, _ = gltfio.global_matrices(oj)
        flash = gltfio.gltf_to_game(gm[3][:3, 3])
        assert np.allclose(flash, game_flash + job['offset'], atol=1e-4), flash
        assert rep['dropped_materials'] == ['decal_logo'], rep['dropped_materials']
        mats = [m['name'] for m in oj['materials']]
        assert mats == ['mtl_test_body', 'mtl_test_mag'], mats
        for prim_i, (bone, want_min) in enumerate((('j_gun', [0.5, 0, -0.25]), ('tag_clip', [2.5, 0, -1.75]))):
            pr = oj['meshes'][prim_i]['primitives'][0]
            jt = gltfio.accessor(oj, obuf, pr['attributes']['JOINTS_0'])[:, 0]
            wt = gltfio.accessor(oj, obuf, pr['attributes']['WEIGHTS_0'])
            assert set(jt.tolist()) == {names.index(bone)}, (bone, jt)
            assert np.allclose(wt[:, 0], 1) and np.allclose(wt[:, 1:], 0)
            pos = gltfio.gltf_to_game(gltfio.accessor(oj, obuf, pr['attributes']['POSITION']))
            assert np.allclose(pos.min(0), want_min, atol=1e-5), (bone, pos.min(0))
        # inverse bind matrices match the output skeleton
        ibm = gltfio.accessor(oj, obuf, oj['skins'][0]['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
        assert max(np.abs(gm[k] @ ibm[i] - np.eye(4)).max() for i, k in enumerate(joints)) < 1e-4
    print('rebind_weapon self-test passed: donor bones kept, tag_flash moved, decal dropped, body on j_gun, '
          'magazine on tag_clip')


if __name__ == '__main__':
    if len(sys.argv) != 2 or sys.argv[1] in ('-h', '--help'):
        print(__doc__)
        sys.exit(0 if len(sys.argv) > 1 else 1)
    if sys.argv[1] == '--self-test':
        self_test()
    else:
        path = os.path.abspath(sys.argv[1])
        print(json.dumps(rebind(resolve(json.load(open(path, encoding='utf8')), os.path.dirname(path))), indent=1))
