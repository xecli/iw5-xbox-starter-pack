# Exports the S1 Heron's models from the editable model file (model/cx_heron.blend) to .glb, one per collection, the
# way OpenAssetTools reads them. Run by ../build.py --from-blend:
#
#   blender -b <cx_heron.blend> --python blender_export_heron.py -- <out folder> <collection> [<collection> ...]
#
# Each collection holds one armature (the stock skeleton the model is bound to) and the meshes of that model; the
# file <out folder>/<collection>_lod0.glb gets them with the same exporter settings blender_make_heron.py uses
# (skinned, +Y up, normals and UVs, material names, no images).
import os
import sys

import bpy

args = sys.argv[sys.argv.index('--') + 1:]
OUT, NAMES = args[0], args[1:]
os.makedirs(OUT, exist_ok=True)


def show(lc):
    """make every collection visible and selectable (hidden ones cannot be exported with use_selection)"""
    lc.exclude = False
    lc.hide_viewport = False
    lc.collection.hide_viewport = False
    lc.collection.hide_select = False
    for c in lc.children:
        show(c)


for c in bpy.context.view_layer.layer_collection.children:
    show(c)
for name in NAMES:
    col = bpy.data.collections.get(name)
    if col is None:
        raise SystemExit(f'CXHERON no collection "{name}" in {bpy.data.filepath}')
    objs = list(col.all_objects)
    arms = [o for o in objs if o.type == 'ARMATURE']
    # the model's meshes: those bound to the armature (parented to it or with an Armature modifier on it)
    meshes = [o for o in objs if o.type == 'MESH' and arms and (o.parent == arms[0] or any(
        md.type == 'ARMATURE' and md.object == arms[0] for md in o.modifiers))]
    if len(arms) != 1 or not meshes:
        raise SystemExit(f'CXHERON collection "{name}" needs one armature and at least one mesh '
                         f'(has {len(arms)} armatures, {len(meshes)} meshes)')
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in arms + meshes:
        o.hide_set(False)
        o.hide_viewport = False
        o.select_set(True)
    bpy.context.view_layer.objects.active = arms[0]
    path = os.path.join(OUT, f'{name}_lod0.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_skins=True,
                              export_animations=False, export_morph=False, export_yup=True, export_apply=False,
                              export_texcoords=True, export_normals=True, export_materials='EXPORT',
                              export_def_bones=False, export_all_influences=False, export_image_format='NONE',
                              export_attributes=False)
    mats = sorted({s.material.name for m in meshes for s in m.material_slots if s.material})
    print(f'CXHERON exported {name}: {len(meshes)} mesh(es), materials {mats} -> {path}')
