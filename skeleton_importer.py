"""
BlendRig Skeleton Importer
Imports Skeleton2D JSON from Unity and creates locked 2D armature
"""

import bpy
import json
import math
from mathutils import Vector, Euler
from .bone_constraints import lock_armature_to_2d, prevent_bone_editing


def import_skeleton_2d(filepath: str) -> bpy.types.Object:
    """
    Import Skeleton2D JSON and create armature.
    
    Args:
        filepath: Path to Skeleton2D JSON file
    
    Returns:
        Created armature object
    """
    # Load JSON
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Validate version
    if data.get('version') != '1.0':
        raise ValueError(f"Unsupported Skeleton2D version: {data.get('version')}")
    
    # Validate required fields
    if 'bones' not in data or not data['bones']:
        raise ValueError("Skeleton2D has no bones")
    
    # Create armature
    armature_obj = create_armature_from_skeleton(data)
    
    # Store metadata as custom properties
    armature_obj['blendrig_imported'] = True
    armature_obj['blendrig_sprite'] = data.get('sprite', '')
    armature_obj['blendrig_ppu'] = data.get('pixelsPerUnit', 100.0)
    armature_obj['blendrig_bone_count'] = len(data['bones'])
    
    # Store bone names for validation
    bone_names = [bone['name'] for bone in data['bones']]
    armature_obj['blendrig_bone_names'] = json.dumps(bone_names)
    
    # Lock to 2D
    lock_armature_to_2d(armature_obj)
    
    # Prevent editing (optional, can be toggled)
    # prevent_bone_editing(armature_obj)
    
    print(f"✅ Imported Skeleton2D: {data.get('sprite')}")
    print(f"   Bones: {len(data['bones'])}")
    print(f"   PPU: {data.get('pixelsPerUnit')}")
    
    return armature_obj


def create_armature_from_skeleton(skeleton_data: dict) -> bpy.types.Object:
    """
    Create Blender armature matching Unity skeleton exactly.
    
    Args:
        skeleton_data: Parsed Skeleton2D JSON
    
    Returns:
        Armature object
    """
    bones_data = skeleton_data['bones']
    sprite_name = skeleton_data.get('sprite', 'skeleton')
    
    # Create armature
    armature = bpy.data.armatures.new(name=f"{sprite_name}_Armature")
    armature_obj = bpy.data.objects.new(name=sprite_name, object_data=armature)
    
    # Link to scene
    bpy.context.collection.objects.link(armature_obj)
    bpy.context.view_layer.objects.active = armature_obj
    
    # Enter edit mode
    bpy.ops.object.mode_set(mode='EDIT')
    
    # Build bone ID to EditBone map
    id_to_edit_bone = {}
    
    # Create all bones
    for bone_data in bones_data:
        bone_id = bone_data['id']
        bone_name = bone_data['name']
        parent_id = bone_data['parentId']
        rest_pos = bone_data['restPosition']
        rest_rot = bone_data['restRotation']  # degrees
        length = bone_data['length']
        
        # Create edit bone
        edit_bone = armature.edit_bones.new(bone_name)
        
        # Set head position (local to parent)
        # In Blender, we need to set world position, so we'll calculate it
        head_pos = Vector((rest_pos['x'], rest_pos['y'], 0.0))
        
        # If has parent, transform to world space
        if parent_id >= 0 and parent_id in id_to_edit_bone:
            parent_bone = id_to_edit_bone[parent_id]
            # Transform local position to parent's space
            parent_matrix = parent_bone.matrix
            head_pos = parent_matrix @ Vector((rest_pos['x'], rest_pos['y'], 0.0, 1.0))
            head_pos = Vector((head_pos.x, head_pos.y, 0.0))
        
        edit_bone.head = head_pos
        
        # Set tail based on rotation and length
        # Unity rotation is Z-axis in degrees
        rot_radians = math.radians(rest_rot)
        tail_offset = Vector((
            length * math.cos(rot_radians),
            length * math.sin(rot_radians),
            0.0
        ))
        edit_bone.tail = head_pos + tail_offset
        
        # Set parent
        if parent_id >= 0 and parent_id in id_to_edit_bone:
            edit_bone.parent = id_to_edit_bone[parent_id]
        
        id_to_edit_bone[bone_id] = edit_bone
    
    # Exit edit mode
    bpy.ops.object.mode_set(mode='OBJECT')
    
    return armature_obj


def validate_skeleton_import(skeleton_data: dict) -> list[str]:
    """
    Validate Skeleton2D data before import.
    
    Args:
        skeleton_data: Parsed JSON data
    
    Returns:
        List of error messages (empty if valid)
    """
    errors = []
    
    # Check version
    if skeleton_data.get('version') != '1.0':
        errors.append(f"SKEL_001: Unsupported version {skeleton_data.get('version')}")
    
    # Check required fields
    if 'sprite' not in skeleton_data or not skeleton_data['sprite']:
        errors.append("SKEL_002: Missing sprite name")
    
    if 'pixelsPerUnit' not in skeleton_data or skeleton_data['pixelsPerUnit'] <= 0:
        errors.append("SKEL_002: Invalid pixelsPerUnit")
    
    if 'bones' not in skeleton_data or not skeleton_data['bones']:
        errors.append("SKEL_002: No bones defined")
        return errors
    
    bones = skeleton_data['bones']
    
    # Check sequential IDs
    for i, bone in enumerate(bones):
        if bone.get('id') != i:
            errors.append(f"SKEL_003: Bone at index {i} has non-sequential ID {bone.get('id')}")
    
    # Check unique names
    names = set()
    for bone in bones:
        name = bone.get('name', '')
        if not name:
            errors.append("SKEL_002: Bone has empty name")
        elif name in names:
            errors.append(f"SKEL_004: Duplicate bone name: {name}")
        else:
            names.add(name)
    
    # Check parent references
    for i, bone in enumerate(bones):
        parent_id = bone.get('parentId', -1)
        if parent_id >= i:
            errors.append(f"SKEL_005: Bone '{bone.get('name')}' has invalid parent reference {parent_id}")
    
    # Check at least one root
    has_root = any(bone.get('parentId', -1) == -1 for bone in bones)
    if not has_root:
        errors.append("SKEL_007: No root bone found")
    
    return errors
