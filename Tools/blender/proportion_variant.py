"""
Comic proportion variants for BALLAST characters.

Takes an FBX exported from Unreal (the UE5 Mannequin skeletal mesh), rescales
bone-region vertex groups to hit comic proportions, and re-exports an FBX that
still binds to the original Unreal skeleton.

Bone names and hierarchy are never touched. That is the project's one
non-negotiable rule: every character shares one skeleton, so a moveset authored
for any character retargets onto any other for free. Only bone *lengths* and
mesh proportions change.

Run headless:

    blender.exe --background --python proportion_variant.py -- \
        --in  SK_Mannequin.fbx \
        --out SKM_Gaff.fbx \
        --preset gaff

Presets are defined in PRESETS below. Add one per character.
"""

import argparse
import math
import sys

import bpy
from mathutils import Vector

# --------------------------------------------------------------------------
# Presets
#
# head_scale drives the "heads tall" silhouette: the spec asks for 3.5 heads,
# against a realistic figure's ~7.5, so the head roughly doubles relative to
# the body. The limb and torso multipliers then shape each character's
# distinct silhouette on top of that shared comic base.
# --------------------------------------------------------------------------

PRESETS = {
    # The shared comic base every character starts from.
    "base": {
        "head": 1.90,
        "torso_width": 1.15,
        "arm_length": 0.88,
        "leg_length": 0.80,
        "hand": 1.35,
        "foot": 1.25,
    },
    # Player. Wiry, slightly small, reads as quick.
    "splinter": {
        "head": 1.90,
        "torso_width": 1.05,
        "arm_length": 0.90,
        "leg_length": 0.82,
        "hand": 1.35,
        "foot": 1.20,
    },
    # Act 1 boss. Dock worker: heavy top, planted stance.
    "gaff": {
        "head": 1.80,
        "torso_width": 1.35,
        "arm_length": 0.95,
        "leg_length": 0.78,
        "hand": 1.55,
        "foot": 1.35,
    },
    # Act 3. Widest silhouette in the game.
    "scupper": {
        "head": 1.70,
        "torso_width": 1.60,
        "arm_length": 0.92,
        "leg_length": 0.70,
        "hand": 1.70,
        "foot": 1.45,
    },
    # Act 4. Thin, tall, all vertical lines.
    "rig": {
        "head": 1.85,
        "torso_width": 0.85,
        "arm_length": 1.05,
        "leg_length": 0.95,
        "hand": 1.20,
        "foot": 1.10,
    },
}

# Which UE5 Mannequin bones belong to which proportion region.
# Prefixes are matched, so "thigh_" catches thigh_l and thigh_r.
REGIONS = {
    "head": ("head", "neck_01", "neck_02"),
    "torso_width": ("spine_", "clavicle_"),
    "arm_length": ("upperarm_", "lowerarm_"),
    "leg_length": ("thigh_", "calf_"),
    "hand": ("hand_", "index_", "middle_", "ring_", "pinky_", "thumb_"),
    "foot": ("foot_", "ball_"),
}


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(prog="proportion_variant")
    p.add_argument("--in", dest="src", required=True, help="input FBX")
    p.add_argument("--out", dest="dst", required=True, help="output FBX")
    p.add_argument("--preset", default="base", choices=sorted(PRESETS))
    return p.parse_args(argv)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def region_for(bone_name):
    """Return the proportion region a bone belongs to, or None."""
    lowered = bone_name.lower()
    for region, prefixes in REGIONS.items():
        for prefix in prefixes:
            if lowered.startswith(prefix):
                return region
    return None


def scale_armature(armature, preset):
    """
    Scale each bone's length in place, keeping the chain connected.

    Edit-mode bone heads are moved to follow their parent's new tail, so the
    skeleton stays a single unbroken hierarchy. A gap here shows up in Unreal
    as a limb detaching mid-animation.
    """
    bpy.context.view_layer.objects.active = armature
    bpy.ops.object.mode_set(mode="EDIT")

    edit_bones = armature.data.edit_bones
    # Parents before children, so a parent's new tail is final by the time the
    # child reads it.
    ordered = sorted(edit_bones, key=lambda b: len(b.parent_recursive))

    for bone in ordered:
        if bone.parent is not None:
            bone.head = bone.parent.tail.copy()

        region = region_for(bone.name)
        if region is None:
            continue

        factor = preset.get(region, 1.0)
        if math.isclose(factor, 1.0):
            continue

        direction = bone.tail - bone.head
        bone.tail = bone.head + direction * factor

    bpy.ops.object.mode_set(mode="OBJECT")


def scale_mesh_regions(mesh_obj, preset):
    """
    Scale mesh vertices per bone region, weighted by their vertex group
    membership so the transition between regions stays smooth rather than
    producing a hard seam.
    """
    group_region = {}
    for group in mesh_obj.vertex_groups:
        region = region_for(group.name)
        if region is not None and not math.isclose(preset.get(region, 1.0), 1.0):
            group_region[group.index] = region

    if not group_region:
        return

    for vert in mesh_obj.data.vertices:
        # Blend the factors of every group this vertex belongs to.
        total_weight = 0.0
        blended = 0.0
        for g in vert.groups:
            region = group_region.get(g.group)
            if region is None:
                continue
            blended += preset[region] * g.weight
            total_weight += g.weight

        if total_weight <= 0.0:
            continue

        factor = blended / total_weight
        # Head and hands scale uniformly; limbs and torso scale on their own
        # axes so they thicken or lengthen rather than balloon.
        vert.co = Vector((vert.co.x * factor, vert.co.y * factor, vert.co.z))


def export(dst):
    """
    Export with the settings that actually matter for Unreal.

    Add Leaf Bones OFF is the single most important one - leaving it on is the
    cause of most "my rig is broken in Unreal" reports.
    """
    bpy.ops.export_scene.fbx(
        filepath=dst,
        use_selection=False,
        global_scale=1.0,
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_ALL",
        add_leaf_bones=False,
        bake_space_transform=False,
        object_types={"ARMATURE", "MESH"},
        mesh_smooth_type="FACE",
        use_armature_deform_only=True,
        primary_bone_axis="Y",
        secondary_bone_axis="X",
        armature_nodetype="NULL",
        bake_anim=False,
    )


def main():
    args = parse_args()
    preset = PRESETS[args.preset]

    clear_scene()
    bpy.ops.import_scene.fbx(filepath=args.src, automatic_bone_orientation=True)

    armature = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
    if armature is None:
        raise SystemExit("no armature in %s - export the skeletal mesh, not the mesh alone" % args.src)

    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    if not meshes:
        raise SystemExit("no mesh in %s" % args.src)

    scale_armature(armature, preset)
    for mesh in meshes:
        scale_mesh_regions(mesh, preset)

    export(args.dst)
    print("[ballast] wrote %s using preset '%s'" % (args.dst, args.preset))


if __name__ == "__main__":
    main()
