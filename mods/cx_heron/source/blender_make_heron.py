# The S1 Heron: builds an ORIGINAL bolt-action sniper rifle on a donor's skeleton in Blender, headless, and exports it
# as a skinned glb. Run by ../build.py (four times for the linked models, twice more for the whole rifle).
#
# blender -b --factory-startup --python blender_make_heron.py -- <donor glb> <root bone> <out glb> <out blend>
#     <material> <out tris json or -> <glow material> [<part> [<scope gun>]]
#
# Besides the rifle, a SECOND material (unlit, see ../build.py) carries the decorations:
#   a string of Christmas lights: a thin dark green wire wound five times around the barrel and run along both upper
#     edges of the forend, with small bulbs in red, green, gold, blue and white;
#   neon tubes: cyan along both sides of the stock and of the chassis, magenta along the scope (tube and objective).
# The decorations' UVs are small patches inside the colour cells of a 4 x 2 palette picture (GLOW_CELLS); they take
# no room in the colour map's atlas.
#
# The gun is made in a fixed GUN FRAME (u forward along the bore, y left, w up; bore axis w = 0, muzzle at u = 38),
# identical for the view and the world model, so both share one UV layout and one texture. It is then moved so the
# muzzle sits on the donor's tag_flash. Every part's size and place follows the stock L96A1 with its default scope
# (checked per region against the stock model's bounds, the eyes from the L96 view anims and the silhouettes). Parts:
#   body (root bone): thumbhole stock (body, toe, lower spar, cheek rest at the stock comb height, rubber pad), wrist
#     with a folding hinge and lever, raked rubber grip, receiver, chassis, magazine well, safety, trigger guard and
#     trigger, forend with a short rail and a sling loop, tapered barrel with an orange band, brake block with a blade,
#     muzzle brake, scope base, scope (axis 2.30 above the bore and rear at u -6.85 as the stock scope; eyecup,
#     recessed ocular lens, tube, saddle with elevation and windage turrets and orange caps, objective, two rings with
#     clamps on bases; on the world model 2.39 further forward, as the stock world scope)
#   magazine with an orange base plate -> tag_clip
#   bolt handle, knob and bolt rib -> j_reload (view model; the L96's rechamber/reload anims move it)
#   bolt shroud -> j_reload_pullback (view model)
# Normals: every part is a closed convex solid, faces recalculated outward; boxes are bevelled (2 segments), faces are
# smooth and edges sharper than 50 degrees are marked sharp, so flat panels stay flat and round parts shade round.
# UVs: per part and per dominant axis one planar chart (no stretching on the main faces, uniform texel density),
# packed into one 0..1 atlas with 6 texel padding at 1024. The tris json (gun frame positions, UVs, part, class per
# triangle) is what the textures were painted from.
import json
import math
import sys

import bmesh
import bpy
from mathutils import Vector

args = sys.argv[sys.argv.index('--') + 1:]
DONOR, ROOT, OUT_GLB, OUT_BLEND, MATERIAL, OUT_TRIS = args[:6]
GLOW_MATERIAL = args[6]
# Optional: argument 8 = which parts to export, 'all' (default), 'body' (the rifle
# without its scope) or 'scope' (the scope alone, on the stock scope attachment model's one bone tag_scope);
# argument 9, for 'scope': "view,u,w" or "world,u,w" = which gun the scope sits on and tag_scope in the gun frame.
PART = args[7] if len(args) > 7 else 'all'
SCOPE_AT = args[8].split(',') if len(args) > 8 else None
SCOPE_NAMES = ('scope_ring', 'ring_base', 'ring_clamp', 'scope_tube', 'objective', 'eyepiece_bell', 'ocular',
               'eyecup', 'turret_', 'neon_scope_')


def selected(name):
    is_scope = name.startswith(SCOPE_NAMES)
    return PART == 'all' or (PART == 'scope') == is_scope
GLOW_CELLS = ['red', 'green', 'gold', 'blue', 'white', 'cyan', 'magenta', 'wire']   # 4 columns x 2 rows

ATLAS = 1024        # texels, the colour map size the padding is counted in
PAD = 6             # texels between charts
SHARP = math.radians(50)   # a 2-segment bevel turns 22.5/45/22.5 degrees: smooth
MUZZLE_U = 38.0
S_W = 2.30          # scope axis height above the bore: the stock L96 scope's axis (NOT tag_scope, which is 0.89 higher)

bpy.ops.wm.read_factory_settings(use_empty=True)
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.import_scene.gltf(filepath=DONOR)
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
for o in [o for o in bpy.data.objects if o.type == 'MESH']:
    bpy.data.objects.remove(o, do_unlink=True)
bones = set(arm.data.bones.keys())


def head(name):
    return arm.matrix_world @ arm.data.bones[name].head_local


if PART == 'scope':
    ts = head('tag_scope')
    flash = ts
    ORIGIN = Vector((ts.x - float(SCOPE_AT[1]), 0.0, ts.z - float(SCOPE_AT[2])))
else:
    flash = head('tag_flash')
    ORIGIN = Vector((flash.x - MUZZLE_U, 0.0, flash.z))
print(f'CXSNIPER donor {DONOR}: root {ROOT}, tag_flash {tuple(round(x, 3) for x in flash)}, gun frame origin '
      f'{tuple(round(x, 3) for x in ORIGIN)}, bones {sorted(bones)}')
for t in ('tag_scope', 'tag_clip', 'j_reload', 'j_reload_pullback'):
    if t in bones:
        p = head(t) - ORIGIN
        print(f'CXSNIPER   {t} in gun frame: u {p.x:.2f} y {p.y:.2f} w {p.z:.2f}')

# ------------------------------------------------------------------ parts (gun frame)
PARTS = []   # dict(name, cls, bone, verts [(u,y,w)], faces [[i..]])


def take(bm, name, cls, bone, bevel=0.0, segments=2):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=bm.verts[:] + bm.edges[:], offset=bevel, offset_type='OFFSET', segments=segments,
                        profile=0.5, affect='EDGES', clamp_overlap=True)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.verts.index_update()
    PARTS.append(dict(name=name, cls=cls, bone=bone, verts=[tuple(v.co) for v in bm.verts],
                      faces=[[v.index for v in f.verts] for f in bm.faces]))
    bm.free()


def hexa(c, name, cls, bone='root', bevel=0.0):
    """8 corners: bottom (w low) [u0y0, u1y0, u1y1, u0y1], then top in the same order"""
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in c]
    for q in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]:
        bm.faces.new([vs[i] for i in q])
    take(bm, name, cls, bone, bevel)


def box(u0, u1, y0, y1, w0, w1, name, cls, bone='root', bevel=0.0):
    hexa([(u0, y0, w0), (u1, y0, w0), (u1, y1, w0), (u0, y1, w0),
          (u0, y0, w1), (u1, y0, w1), (u1, y1, w1), (u0, y1, w1)], name, cls, bone, bevel)


def cyl(axis, a0, a1, r0, r1, c, name, cls, bone='root', n=12, caps=(True, True)):
    """frustum along axis 'u', 'y' or 'w' from a0 (radius r0) to a1 (radius r1); c = centre in the other two axes"""
    bm = bmesh.new()
    rings = []
    for a, r in ((a0, r0), (a1, r1)):
        ring = []
        for i in range(n):
            t = 2 * math.pi * (i + 0.5) / n
            p, q = r * math.cos(t), r * math.sin(t)
            if axis == 'u':
                co = (a, c[0] + p, c[1] + q)
            elif axis == 'y':
                co = (c[0] + p, a, c[1] + q)
            else:
                co = (c[0] + p, c[1] + q, a)
            ring.append(bm.verts.new(co))
        rings.append(ring)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([rings[0][i], rings[0][j], rings[1][j], rings[1][i]])
    if caps[0]:
        bm.faces.new(rings[0])
    if caps[1]:
        bm.faces.new(rings[1])
    if not all(caps):
        # an open end: recalc_face_normals needs a closed shell, so orient the sides from the axis outward
        take_open(bm, axis, c, name, cls, bone)
        return
    take(bm, name, cls, bone)


def take_open(bm, axis, c, name, cls, bone):
    """orient an open frustum: sides away from the axis, the one cap away from the part's middle along the axis"""
    k = {'u': 0, 'y': 1, 'w': 2}[axis]
    others = [i for i in range(3) if i != k]
    mid = sum((v.co[k] for v in bm.verts), 0.0) / len(bm.verts)
    bm.normal_update()
    for f in bm.faces:
        cen = f.calc_center_median()
        if len(f.verts) > 4:
            out = Vector((0, 0, 0))
            out[k] = cen[k] - mid
        else:
            out = Vector((0, 0, 0))
            out[others[0]] = cen[others[0]] - c[0]
            out[others[1]] = cen[others[1]] - c[1]
        if f.normal.dot(out) < 0:
            f.normal_flip()
    bm.normal_update()
    bm.verts.index_update()
    PARTS.append(dict(name=name, cls=cls, bone=bone, verts=[tuple(v.co) for v in bm.verts],
                      faces=[[v.index for v in f.verts] for f in bm.faces], open=True))
    bm.free()


def disc(axis, a, r, c, facing, name, cls, bone='root', n=16):
    """one n-gon at axis position a facing +1 / -1 along the axis (scope lenses closing the open bells)"""
    bm = bmesh.new()
    ring = []
    for i in range(n):
        t = 2 * math.pi * (i + 0.5) / n
        p, q = r * math.cos(t), r * math.sin(t)
        ring.append(bm.verts.new((a, c[0] + p, c[1] + q)))
    f = bm.faces.new(ring)
    bm.normal_update()
    if f.normal.x * facing < 0:
        f.normal_flip()
    bm.verts.index_update()
    PARTS.append(dict(name=name, cls=cls, bone=bone, verts=[tuple(v.co) for v in bm.verts],
                      faces=[[v.index for v in f.verts] for f in bm.faces], open=True))
    bm.free()


def annulus(a0, a1, rin, rout, c, name, cls, bone='root', n=16):
    """a closed ring solid along u from a0 to a1 (inner radius rin, outer rout) around the axis at c = (y, w)"""
    bm = bmesh.new()
    rings = []
    for a, r in ((a0, rout), (a1, rout), (a1, rin), (a0, rin)):
        rings.append([bm.verts.new((a, c[0] + r * math.cos(2 * math.pi * (i + 0.5) / n),
                                    c[1] + r * math.sin(2 * math.pi * (i + 0.5) / n))) for i in range(n)])
    for k in range(4):
        r0, r1 = rings[k], rings[(k + 1) % 4]
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new([r0[i], r0[j], r1[j], r1[i]])
    take(bm, name, cls, bone)


def sphere(c, r, name, cls, bone='root'):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=r)
    for v in bm.verts:
        v.co += Vector(c)
    take(bm, name, cls, bone)


VIEW_BOLT = 'j_reload' in bones or (PART == 'scope' and SCOPE_AT[0] == 'view')
BOLT = 'j_reload' if 'j_reload' in bones else 'root'
SHROUD = 'j_reload_pullback' if 'j_reload_pullback' in bones else 'root'
# The stock scope models sit 2.39 further forward on the world model than on the view model (rear of
# viewmodel_l96a1_scope_iw5 at u -6.85, of weapon_l96a1_scope_iw5 at u -4.46, both on their tag_scope); ours follows.
SDU = 0.0 if VIEW_BOLT else 2.39
# Sizes and positions follow the stock L96A1 (per-region bounds within max(0.25, 5 %) of the stock model). Sideways: the
# gun frame's y is the gun's LEFT (the L96 bolt handle is on the right, y < 0).

# stock: rubber pad, body (thumbhole stock: its front face slants down to the thumbhole), toe, cheek rest,
# lower spar closing the thumbhole
hexa([(-19.92, -0.98, -6.35), (-19.30, -0.98, -6.35), (-19.30, 0.98, -6.35), (-19.92, 0.98, -6.35),
      (-19.62, -0.98, -0.30), (-19.30, -0.98, -0.30), (-19.30, 0.98, -0.30), (-19.62, 0.98, -0.30)],
     'butt_pad', 'rubber', bevel=0.10)
hexa([(-19.30, -0.95, -4.60), (-9.60, -0.95, -4.60), (-9.60, 0.95, -4.60), (-19.30, 0.95, -4.60),
      (-19.30, -0.95, -0.30), (-11.40, -0.95, -0.30), (-11.40, 0.95, -0.30), (-19.30, 0.95, -0.30)],
     'butt', 'camo', bevel=0.14)
hexa([(-19.30, -0.80, -6.25), (-16.6, -0.80, -6.0), (-16.6, 0.80, -6.0), (-19.30, 0.80, -6.25),
      (-19.30, -0.80, -4.40), (-15.6, -0.80, -4.40), (-15.6, 0.80, -4.40), (-19.30, 0.80, -4.40)],
     'stock_toe', 'camo', bevel=0.10)
box(-17.2, -11.7, -0.62, 0.62, -0.42, 0.02, 'cheek_rest', 'camo', bevel=0.12)
hexa([(-11.6, -0.55, -5.90), (-8.6, -0.55, -6.20), (-8.6, 0.55, -6.20), (-11.6, 0.55, -5.90),
      (-12.8, -0.55, -4.50), (-8.6, -0.55, -4.75), (-8.6, 0.55, -4.75), (-12.8, 0.55, -4.50)],
     'stock_spar', 'camo', bevel=0.08)
# wrist, folding hinge with its lever (right), raked grip
box(-12.0, -5.6, -0.85, 0.85, -2.45, -0.75, 'wrist', 'camo', bevel=0.12)
box(-9.62, -8.36, -1.05, 1.35, -2.42, -0.75, 'hinge', 'metal', bevel=0.06)
box(-8.60, -8.36, -1.70, -1.00, -2.28, -0.80, 'hinge_lever', 'accent', bevel=0.04)
hexa([(-9.3, -0.80, -6.76), (-6.3, -0.80, -6.76), (-6.3, 0.80, -6.76), (-9.3, 0.80, -6.76),
      (-7.9, -0.80, -2.1), (-5.4, -0.80, -2.1), (-5.4, 0.80, -2.1), (-7.9, 0.80, -2.1)],
     'grip', 'rubber', bevel=0.18)
# receiver, chassis, magazine well, safety (left), trigger guard and trigger
cyl('u', -5.0, 5.0, 0.78, 0.78, (0, 0.05), 'receiver', 'camo', n=12)
cyl('u', 4.6, 5.3, 0.86, 0.86, (0, 0.05), 'recoil_ring', 'metal', n=12)
box(-6.0, 5.0, -1.0, 1.0, -2.30, -0.25, 'chassis', 'camo', bevel=0.10)
box(-3.3, 3.3, -0.85, 0.85, -3.05, -2.20, 'mag_well', 'metal', bevel=0.06)
box(-5.25, -4.70, 0.80, 1.62, -1.70, -1.18, 'safety', 'accent', bevel=0.05)
box(-5.9, -3.1, -0.22, 0.22, -4.20, -3.95, 'guard_bar', 'metal', bevel=0.05)
box(-3.4, -3.1, -0.22, 0.22, -4.20, -2.90, 'guard_post', 'metal', bevel=0.05)
hexa([(-4.8, -0.09, -3.5), (-4.5, -0.09, -3.5), (-4.5, 0.09, -3.5), (-4.8, 0.09, -3.5),
      (-4.4, -0.09, -2.25), (-4.1, -0.09, -2.25), (-4.1, 0.09, -2.25), (-4.4, 0.09, -2.25)],
     'trigger', 'dark')
# magazine on tag_clip
hexa([(-2.05, -0.47, -4.80), (1.95, -0.47, -4.80), (1.95, 0.47, -4.80), (-2.05, 0.47, -4.80),
      (-2.30, -0.47, -1.80), (1.70, -0.47, -1.80), (1.70, 0.47, -1.80), (-2.30, 0.47, -1.80)],
     'magazine', 'mag', bone='tag_clip', bevel=0.08)
box(-2.2, 2.0, -0.52, 0.52, -5.05, -4.78, 'mag_base', 'accent', bone='tag_clip', bevel=0.06)
# forend with a short rail and a flat sling loop (left); barrel, band, brake block with a blade, brake
hexa([(5.0, -1.0, -2.40), (14.6, -1.0, -2.40), (14.6, 1.0, -2.40), (5.0, 1.0, -2.40),
      (5.0, -1.0, -0.05), (15.3, -1.0, -0.05), (15.3, 1.0, -0.05), (5.0, 1.0, -0.05)],
     'forend', 'camo', bevel=0.12)
box(9.0, 14.0, -0.40, 0.40, -2.62, -2.38, 'forend_rail', 'metal', bevel=0.04)
box(14.2, 14.9, 0.95, 1.75, -1.09, -0.94, 'sling_loop', 'metal')
cyl('u', 5.3, 33.6, 0.72, 0.55, (0, 0), 'barrel', 'metal', n=16)
cyl('u', 32.4, 32.8, 0.62, 0.62, (0, 0), 'barrel_band', 'accent', n=16)
box(33.6, 35.0, -0.62, 0.62, -0.74, 0.88, 'brake_block', 'metal', bevel=0.08)
box(33.9, 34.7, -0.14, 0.14, 0.86, 1.12, 'brake_blade', 'accent', bevel=0.03)
cyl('u', 35.0, 37.7, 0.60, 0.60, (0, 0), 'brake', 'metal', n=12)
cyl('u', 37.7, 38.0, 0.60, 0.48, (0, 0), 'brake_tip', 'metal', n=12)
for k, (a, b) in enumerate(((35.5, 36.1), (36.5, 37.1))):
    for side in (-1, 1):
        y0, y1 = (0.54, 0.66) if side > 0 else (-0.66, -0.54)
        box(a, b, y0, y1, -0.26, 0.26, f'brake_port{k}{"l" if side > 0 else "r"}', 'dark')
# scope base on the receiver
box(-5.0, 5.0, -0.45, 0.45, 0.62, 0.86, 'scope_base', 'metal', bevel=0.03)
# scope: axis S_W above the bore (the stock scope's axis), rear at u -6.85, front at 7.82 (view; world + SDU)
for k, (a, b) in enumerate(((-4.4, -3.6), (1.6, 2.4))):
    cyl('u', a + SDU, b + SDU, 0.80, 0.80, (0, S_W), f'scope_ring{k}', 'scope', n=16)
    box(a + SDU, b + SDU, -0.32, 0.32, 0.80, S_W - 0.55, f'ring_base{k}', 'metal', bevel=0.04)
    box(a + 0.15 + SDU, b - 0.15 + SDU, -1.05, 1.05, S_W - 0.18, S_W + 0.18, f'ring_clamp{k}', 'metal', bevel=0.04)
cyl('u', -4.3 + SDU, 2.6 + SDU, 0.62, 0.62, (0, S_W), 'scope_tube', 'scope', n=16)
cyl('u', 2.6 + SDU, 4.4 + SDU, 0.62, 1.04, (0, S_W), 'objective_bell', 'scope', n=16)
cyl('u', 4.4 + SDU, 7.82 + SDU, 1.04, 1.04, (0, S_W), 'objective', 'scope', n=16, caps=(True, False))
disc('u', 7.82 + SDU, 1.04, (0, S_W), +1, 'objective_lens', 'glass')
cyl('u', -5.0 + SDU, -4.3 + SDU, 0.80, 0.62, (0, S_W), 'eyepiece_bell', 'scope', n=16)
cyl('u', -6.69 + SDU, -5.0 + SDU, 0.80, 0.80, (0, S_W), 'ocular', 'scope', n=16, caps=(False, True))
disc('u', -6.69 + SDU, 0.80, (0, S_W), -1, 'ocular_lens', 'glass')
annulus(-6.85 + SDU, -6.69 + SDU, 0.62, 0.80, (0, S_W), 'eyecup', 'rubber')
box(-1.5 + SDU, 1.0 + SDU, -0.72, 0.72, S_W - 0.72, S_W + 0.75, 'turret_saddle', 'scope', bevel=0.10)
cyl('w', S_W + 0.70, S_W + 1.40, 0.42, 0.42, (-0.95 + SDU, 0), 'turret_elev', 'scope', n=16)
cyl('w', S_W + 1.40, S_W + 1.48, 0.38, 0.38, (-0.95 + SDU, 0), 'turret_elev_cap', 'accent', n=16)
cyl('y', 0.68, 1.15, 0.42, 0.42, (0.25 + SDU, S_W), 'turret_wind', 'scope', n=16)
cyl('y', 1.15, 1.23, 0.38, 0.38, (0.25 + SDU, S_W), 'turret_wind_cap', 'accent', n=16)
# bolt: shroud on j_reload_pullback, handle, knob and rib on j_reload (handle on the right, y < 0)
cyl('u', -5.6, -4.4, 0.62, 0.62, (0, 0.05), 'bolt_shroud', 'steel', bone=SHROUD, n=12)
cyl('u', -5.74, -5.6, 0.42, 0.62, (0, 0.05), 'bolt_shroud_cap', 'steel', bone=SHROUD, n=12)
cyl('y', -0.95, -0.70, 0.28, 0.28, (-4.35, 0.45), 'bolt_collar', 'steel', bone=BOLT, n=12)
cyl('y', -1.95, -0.95, 0.16, 0.16, (-4.35, 0.62), 'bolt_stem', 'steel', bone=BOLT, n=10)
sphere((-4.62, -2.22, 0.70), 0.35, 'bolt_knob', 'steel', bone=BOLT)
box(-4.3, 1.0, -0.95, -0.72, -0.12, 0.32, 'bolt_rib', 'steel', bone=BOLT, bevel=0.04)


# ------------------------------------------------------------------ decorations (second material, cls 'glow:<cell>')
def tube(p0, p1, r, name, cell, n=6):
    """a closed n-sided prism from p0 to p1 (any direction)"""
    a, b = Vector(p0), Vector(p1)
    d = (b - a).normalized()
    side = d.cross(Vector((0, 0, 1)))
    if side.length < 1e-4:
        side = d.cross(Vector((0, 1, 0)))
    side.normalize()
    up = side.cross(d)
    bm = bmesh.new()
    rings = []
    for c in (a, b):
        rings.append([bm.verts.new(c + r * (math.cos(2 * math.pi * (i + 0.5) / n) * side
                                            + math.sin(2 * math.pi * (i + 0.5) / n) * up)) for i in range(n)])
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([rings[0][i], rings[0][j], rings[1][j], rings[1][i]])
    bm.faces.new(rings[0])
    bm.faces.new(rings[1])
    take(bm, name, 'glow:' + cell, 'root')


def bulb(c, out, name, cell, r=0.16, stretch=1.5):
    """a small bulb at c, longer along the direction 'out' (away from what it sits on)"""
    o = Vector(out).normalized()
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=6, v_segments=4, radius=r)
    for v in bm.verts:
        v.co = v.co + o * (v.co.dot(o) * (stretch - 1.0)) + Vector(c)
    take(bm, name, 'glow:' + cell, 'root')


def barrel_r(u):
    return 0.72 + (0.55 - 0.72) * (u - 5.3) / (33.6 - 5.3)


LIGHTS = ['red', 'green', 'gold', 'blue', 'white']
# the string on the barrel: five turns from u 16.0 to 31.8, a bulb every third wire segment
TURNS, SEG = 5, 9
pts = []
for i in range(TURNS * SEG + 1):
    f = i / (TURNS * SEG)
    u = 16.0 + (31.8 - 16.0) * f
    a = 2 * math.pi * TURNS * f + math.radians(35)
    pts.append((u, a))
for i in range(len(pts) - 1):
    (u0, a0), (u1, a1) = pts[i], pts[i + 1]
    r0, r1 = barrel_r(u0) + 0.035, barrel_r(u1) + 0.035
    tube((u0, r0 * math.cos(a0), r0 * math.sin(a0)), (u1, r1 * math.cos(a1), r1 * math.sin(a1)), 0.042,
         f'wire_barrel{i}', 'wire', n=3)
nb = 0
for i in range(1, len(pts), 3):
    u, a = pts[i]
    r = barrel_r(u) + 0.17
    bulb((u, r * math.cos(a), r * math.sin(a)), (0, math.cos(a), math.sin(a)), f'bulb_barrel{nb}', LIGHTS[nb % 5])
    nb += 1
# along both upper edges of the forend (u 5.6 .. 14.4), bulbs pointing out and up
for side, tag in ((1, 'l'), (-1, 'r')):
    tube((5.6, side * 1.03, -0.30), (14.4, side * 1.03, -0.30), 0.042, f'wire_forend{tag}', 'wire', n=3)
    for k in range(6):
        u = 6.3 + k * 1.5
        bulb((u, side * 1.15, -0.20), (0, side * 0.8, 0.6), f'bulb_forend{tag}{k}', LIGHTS[(k + (2 if side < 0 else 0)) % 5])
# the string crosses from the forend to the barrel
tube((14.4, 1.03, -0.30), (16.0, (barrel_r(16.0) + 0.035) * math.cos(math.radians(35)),
                             (barrel_r(16.0) + 0.035) * math.sin(math.radians(35))), 0.042, 'wire_link', 'wire', n=3)
# neon: cyan along the stock and the chassis, magenta along the scope
for side, tag in ((1, 'l'), (-1, 'r')):
    tube((-18.9, side * 1.02, -1.60), (-11.5, side * 1.02, -1.60), 0.075, f'neon_stock{tag}', 'cyan')
    tube((-18.9, side * 1.02, -3.40), (-10.4, side * 1.02, -3.40), 0.075, f'neon_stock_low{tag}', 'cyan')
    tube((-5.6, side * 1.07, -2.00), (4.8, side * 1.07, -2.00), 0.075, f'neon_chassis{tag}', 'cyan')
    a = math.radians(50)   # from the top of the scope towards the side
    for u0, u1, rr, nm in ((-3.45, -1.65, 0.62, 'tube'), (4.55, 7.70, 1.04, 'objective')):
        r = rr + 0.07
        tube((u0 + SDU, side * r * math.sin(a), S_W + r * math.cos(a)),
             (u1 + SDU, side * r * math.sin(a), S_W + r * math.cos(a)), 0.07, f'neon_scope_{nm}{tag}', 'magenta')

# ------------------------------------------------------------------ UV charts: per part and dominant axis
AXES = {0: (1, 2), 1: (0, 2), 2: (0, 1)}   # projection plane per dominant axis (u,y,w index)


def face_normal(vs):
    n = Vector((0, 0, 0))
    for i in range(len(vs)):
        a, b = Vector(vs[i]), Vector(vs[(i + 1) % len(vs)])
        n.x += (a.y - b.y) * (a.z + b.z)
        n.y += (a.z - b.z) * (a.x + b.x)
        n.z += (a.x - b.x) * (a.y + b.y)
    return n.normalized() if n.length > 1e-12 else n


charts = {}   # (part index, axis, sign) -> list of face indices in the part
for pi, p in enumerate(PARTS):
    p['face_chart'] = []
    if p['cls'].startswith('glow:'):
        continue          # decorations: no chart, no room in the atlas (palette UVs below)
    for fi, f in enumerate(p['faces']):
        n = face_normal([p['verts'][i] for i in f])
        k = max(range(3), key=lambda i: abs(n[i]))
        key = (pi, k, 1 if n[k] >= 0 else -1)
        charts.setdefault(key, []).append(fi)
        p['face_chart'].append(key)


def proj(co, k):
    a, b = AXES[k]
    # s along the first axis, t downward in the image for w (higher w = smaller t)
    return co[a], (-co[b] if b == 2 else co[b])


rects = {}
for key, faces in charts.items():
    pi, k, sg = key
    p = PARTS[pi]
    pts = [proj(p['verts'][i], k) for f in faces for i in p['faces'][f]]
    s0, s1 = min(q[0] for q in pts), max(q[0] for q in pts)
    t0, t1 = min(q[1] for q in pts), max(q[1] for q in pts)
    rects[key] = (s0, t0, s1 - s0, t1 - t0)


def pack(density):
    """shelf packing, tallest first; returns {key: (x, y)} in texels or None if it does not fit"""
    order = sorted(rects, key=lambda k: (-rects[k][3], -rects[k][2], k))
    x = y = shelf = PAD
    out = {}
    for key in order:
        w = rects[key][2] * density
        h = rects[key][3] * density
        if x + w + PAD > ATLAS:
            x, y = PAD, y + shelf + PAD
            shelf = 0
        if w + 2 * PAD > ATLAS or y + h + PAD > ATLAS:
            return None
        out[key] = (x, y)
        x += w + PAD
        shelf = max(shelf, h)
    return out


density = 80.0
while True:
    placed = pack(density)
    if placed:
        break
    density *= 0.98
print(f'CXSNIPER atlas: {len(charts)} charts, density {density:.2f} texels per unit at {ATLAS}')

# ------------------------------------------------------------------ one mesh
verts, faces, uvs, groups, face_part = [], [], [], [], []
tris_out = []
for pi, p in enumerate(PARTS):
    if not selected(p['name']):
        continue
    base = len(verts)
    verts += [Vector(v) + ORIGIN for v in p['verts']]
    groups += [ROOT if p['bone'] == 'root' else p['bone']] * len(p['verts'])
    if p['cls'].startswith('glow:'):
        # a small planar patch (per face, by dominant axis) around the centre of the part's palette cell: real,
        # non-degenerate UVs (tangents can be built), every texel of the patch the cell's colour
        cell = GLOW_CELLS.index(p['cls'][5:])
        cu, cv = (cell % 4 + 0.5) / 4, (cell // 4 + 0.5) / 2
        lo = [min(v[i] for v in p['verts']) for i in range(3)]
        hi = [max(v[i] for v in p['verts']) for i in range(3)]
        ext = max(hi[i] - lo[i] for i in range(3)) or 1.0
        for f in p['faces']:
            n = face_normal([p['verts'][i] for i in f])
            k = max(range(3), key=lambda i: abs(n[i]))
            a, b = AXES[k]
            fuv = [(cu + ((p['verts'][i][a] - lo[a]) / ext - 0.5) * 0.10,
                    cv + ((p['verts'][i][b] - lo[b]) / ext - 0.5) * 0.20 * (-1 if b == 2 else 1)) for i in f]
            faces.append([base + i for i in f])
            uvs.append(fuv)
            face_part.append(pi)
        continue
    for fi, f in enumerate(p['faces']):
        key = p['face_chart'][fi]
        s0, t0, _, _ = rects[key]
        px, py = placed[key]
        fuv = []
        for i in f:
            s, t = proj(p['verts'][i], key[1])
            fuv.append(((px + (s - s0) * density) / ATLAS, (py + (t - t0) * density) / ATLAS))
        faces.append([base + i for i in f])
        uvs.append(fuv)
        face_part.append(pi)
        n = face_normal([p['verts'][i] for i in f])
        for j in range(1, len(f) - 1):
            idx = (0, j, j + 1)
            tris_out.append(dict(part=p['name'], cls=p['cls'], axis=(key[1] + 1) * key[2],
                                 p=[list(p['verts'][f[a]]) for a in idx], uv=[list(fuv[a]) for a in idx],
                                 n=list(n)))

me = bpy.data.meshes.new('cx_heron')
me.from_pydata([tuple(v) for v in verts], [], faces)
me.update()
uvl = me.uv_layers.new(name='UVMap')
li = 0
for poly, fuv in zip(me.polygons, uvs):
    for k, loop in enumerate(poly.loop_indices):
        # glTF/OAT keep v as stored; Blender's v points up, the exporter flips it back (v_gltf = 1 - v_blender)
        uvl.data[loop].uv = (fuv[k][0], 1.0 - fuv[k][1])
obj = bpy.data.objects.new('cx_heron', me)
bpy.context.scene.collection.objects.link(obj)

# smooth faces, sharp edges by angle
bm = bmesh.new()
bm.from_mesh(me)
sharp = 0
for f in bm.faces:
    f.smooth = True
for e in bm.edges:
    if len(e.link_faces) == 2:
        if e.calc_face_angle(0.0) > SHARP:
            e.smooth = False
            sharp += 1
    else:
        e.smooth = False
bm.to_mesh(me)
bm.free()
me.update()

mat = bpy.data.materials.new(MATERIAL)
mat.use_nodes = True
me.materials.append(mat)
glow = bpy.data.materials.new(GLOW_MATERIAL)
glow.use_nodes = True
me.materials.append(glow)
glow_faces = 0
for poly, pi in zip(me.polygons, face_part):
    if PARTS[pi]['cls'].startswith('glow:'):
        poly.material_index = 1
        glow_faces += 1
print(f'CXSNIPER decorations: {sum(1 for p in PARTS if p["cls"].startswith("glow:"))} parts, {glow_faces} faces on '
      f'{GLOW_MATERIAL}')

for name in sorted(set(groups)):
    g = obj.vertex_groups.new(name=name)
    g.add([i for i, n in enumerate(groups) if n == name], 1.0, 'REPLACE')
obj.parent = arm
mod = obj.modifiers.new('Armature', 'ARMATURE')
mod.object = arm

per_bone = {n: groups.count(n) for n in sorted(set(groups))}
print(f'CXSNIPER mesh: {len(me.vertices)} vertices, {len(me.polygons)} faces, {len(tris_out)} triangles, '
      f'{len(PARTS)} parts, {sharp} sharp edges, vertices per bone {per_bone}, material {MATERIAL}')
if OUT_TRIS != '-':
    with open(OUT_TRIS, 'w') as f:
        json.dump(dict(atlas=ATLAS, density=density, muzzle_u=MUZZLE_U, scope_w=S_W,
                       parts={p['name']: p['cls'] for p in PARTS}, tris=tris_out), f)
for o in bpy.data.objects:
    o.select_set(o in (obj, arm))
bpy.context.view_layer.objects.active = arm
bpy.ops.export_scene.gltf(filepath=OUT_GLB, export_format='GLB', use_selection=True, export_skins=True,
                          export_animations=False, export_morph=False, export_yup=True, export_apply=False,
                          export_texcoords=True, export_normals=True, export_materials='EXPORT',
                          export_def_bones=False, export_all_influences=False, export_image_format='NONE',
                          export_attributes=False)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print('CXSNIPER exported', OUT_GLB, OUT_BLEND)
