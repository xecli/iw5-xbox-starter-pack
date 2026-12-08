# Puts the S1 Heron's models into one editable Blender file (model/cx_heron.blend), with the textures assigned for
# viewing. Run by ../build.py --save-model after a --generate build; you do not need it to edit the model.
#
#   blender -b --factory-startup --python blender_assemble_heron.py -- <textures folder> <out .blend>
#       <collection>=<glb> [<collection>=<glb> ...]
#
# Each .glb (armature + mesh, as OpenAssetTools reads it) goes into its own collection named after the model. The
# armature is renamed <collection>_skeleton and the mesh <collection>. Both models share the two materials
# mq/mtl_cx_heron and mq/mtl_cx_heron_glow (the names the build binds to; keep them). Their node trees only show the
# textures in Blender: the game material is made by build.py. Texture paths are stored relative to the .blend.
import os
import sys

import bpy

args = sys.argv[sys.argv.index('--') + 1:]
TEX, OUT, PAIRS = args[0], args[1], [a.split('=', 1) for a in args[2:]]
MAT, GLOW = 'mq/mtl_cx_heron', 'mq/mtl_cx_heron_glow'
SHOW = {'viewmodel_cx_heron', 'viewmodel_l96a1_scope_iw5'}

bpy.ops.wm.read_factory_settings(use_empty=True)
for name, glb in PAIRS:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb)
    # (the importer's bone display shapes stay in its own collection glTF_not_exported)
    new = [o for o in bpy.data.objects if o not in before
           and not any(c.name.startswith('glTF_not_exported') for c in o.users_collection)]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    for o in new:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
        if o.type == 'ARMATURE':
            o.name = f'{name}_skeleton'
        elif o.type == 'MESH':
            o.name = name
            o.data.name = name
    # one shared material per name (the importer makes "<name>.001" for repeats)
    for o in new:
        if o.type != 'MESH':
            continue
        for slot in o.material_slots:
            m = slot.material
            base = m.name.rsplit('.', 1)[0] if m and m.name[-4:-3] == '.' and m.name[-3:].isdigit() else None
            if base and base in bpy.data.materials:
                slot.material = bpy.data.materials[base]
    lc = bpy.context.view_layer.layer_collection.children[name]
    lc.hide_viewport = name not in SHOW
for m in [m for m in bpy.data.materials if m.users == 0]:
    bpy.data.materials.remove(m)


def tex(nodes, file, colour):
    n = nodes.new('ShaderNodeTexImage')
    n.image = bpy.data.images.load(os.path.join(TEX, file))
    n.image.colorspace_settings.name = 'sRGB' if colour else 'Non-Color'
    n.image.alpha_mode = 'CHANNEL_PACKED'
    return n


for name in (MAT, GLOW):
    m = bpy.data.materials.get(name)
    if m is None:
        continue
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    if name == GLOW:
        t = tex(nt.nodes, 'cx_heron_glow_col.png', True)
        nt.links.new(t.outputs['Color'], bsdf.inputs['Base Color'])
        nt.links.new(t.outputs['Color'], bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = 2.0
        continue
    # The colour map's alpha is the camo mask, not transparency: the colour alone is shown (it is the default look
    # brightened where the camo goes, see paint_heron.py).
    c = tex(nt.nodes, 'cx_heron_col.png', True)
    nt.links.new(c.outputs['Color'], bsdf.inputs['Base Color'])
    s = tex(nt.nodes, 'cx_heron_spc.png', False)
    inv = nt.nodes.new('ShaderNodeMath')
    inv.operation = 'SUBTRACT'
    inv.inputs[0].default_value = 1.0
    nt.links.new(s.outputs['Alpha'], inv.inputs[1])
    nt.links.new(inv.outputs['Value'], bsdf.inputs['Roughness'])
    # The game's normal map: x in red, y in green pointing down the image; Blender wants y up and a z channel.
    nm = tex(nt.nodes, 'cx_heron_nml.png', False)
    sep = nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(nm.outputs['Color'], sep.inputs['Color'])
    flip = nt.nodes.new('ShaderNodeMath')
    flip.operation = 'SUBTRACT'
    flip.inputs[0].default_value = 1.0
    nt.links.new(sep.outputs['Green'], flip.inputs[1])
    comb = nt.nodes.new('ShaderNodeCombineColor')
    nt.links.new(sep.outputs['Red'], comb.inputs['Red'])
    nt.links.new(flip.outputs['Value'], comb.inputs['Green'])
    comb.inputs['Blue'].default_value = 1.0
    nmap = nt.nodes.new('ShaderNodeNormalMap')
    nt.links.new(comb.outputs['Color'], nmap.inputs['Color'])
    nt.links.new(nmap.outputs['Normal'], bsdf.inputs['Normal'])

os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
# texture paths relative to the .blend, with forward slashes (they work on every system)
rel = os.path.relpath(os.path.abspath(TEX), os.path.dirname(os.path.abspath(OUT))).replace(os.sep, '/')
for im in bpy.data.images:
    if im.filepath:
        im.filepath = f'//{rel}/{os.path.basename(im.filepath)}'
bpy.ops.wm.save_as_mainfile(filepath=OUT, relative_remap=False, compress=True)
print('CXHERON assembled', OUT, [n for n, _ in PAIRS], sorted(m.name for m in bpy.data.materials))
