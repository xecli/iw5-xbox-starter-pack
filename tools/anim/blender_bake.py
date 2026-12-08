"""Blender (4.5, headless) side of the retarget: import one source animation (FBX from Mixamo, or BVH) and write the
world matrices of every bone of its armature, rest pose and every frame at 30 fps, to a .npz for retarget.py.

Run:  blender --background --factory-startup --python blender_bake.py -- <in.fbx|in.bvh> <out.npz> [--fps 30]

The scene is empty at start (factory settings). The scene frame rate is set to the wanted rate BEFORE import, so the
FBX importer places keys at that rate and the BVH importer scales its frame time to it (use_fps_scale); every whole
frame from the first to the last key is then sampled. Matrices are Blender world space (Z up, metres for FBX after its
unit scale, BVH units as stored). The bone's own axis convention does not matter: retarget.py only uses rotations
relative to the rest pose and joint positions.
"""
import sys

import bpy
import numpy as np


def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    src, out = argv[0], argv[1]
    fps = int(argv[argv.index('--fps') + 1]) if '--fps' in argv else 30
    scene = bpy.context.scene
    scene.render.fps = fps
    scene.render.fps_base = 1.0
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    low = src.lower()
    if low.endswith('.fbx'):
        bpy.ops.import_scene.fbx(filepath=src, automatic_bone_orientation=False, ignore_leaf_bones=False)
    elif low.endswith('.bvh'):
        bpy.ops.import_anim.bvh(filepath=src, use_fps_scale=True, update_scene_fps=False, update_scene_duration=True,
                                rotate_mode='NATIVE', axis_forward='-Z', axis_up='Y')
    else:
        raise SystemExit(f'unknown source type: {src}')
    arms = [o for o in scene.objects if o.type == 'ARMATURE']
    if len(arms) != 1:
        raise SystemExit(f'expected one armature, found {len(arms)}')
    arm = arms[0]
    act = arm.animation_data.action if arm.animation_data else None
    if act is None:
        raise SystemExit('the armature has no action')
    f0, f1 = (int(round(x)) for x in act.frame_range)
    bones = list(arm.data.bones)
    names = [b.name for b in bones]
    parents = [names.index(b.parent.name) if b.parent else -1 for b in bones]
    rest = np.array([np.array(arm.matrix_world @ b.matrix_local) for b in bones])
    frames = []
    for f in range(f0, f1 + 1):
        scene.frame_set(f)
        mw = arm.matrix_world
        frames.append([np.array(mw @ arm.pose.bones[n].matrix) for n in names])
    np.savez_compressed(out, names=np.array(names), parents=np.array(parents), rest=rest,
                        frames=np.array(frames), fps=fps, source=src, armature=arm.name)
    print(f'BAKED {len(names)} bones, frames {f0}..{f1} ({f1 - f0 + 1}) at {fps} fps -> {out}')


main()
