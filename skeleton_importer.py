"""
BlendRig Skeleton Importer
Imports Skeleton2D JSON from Unity and creates locked 2D armature with Sprite Reference
"""

import bpy
import json
import math
import os
from mathutils import Vector, Euler, Matrix
from .bone_constraints import lock_armature_to_2d

def import_skeleton_2d(filepath: str) -> bpy.types.Object:
    """
    Import Skeleton2D JSON and create armature + sprite visualization.
    """
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # 1. Create Armature using World Coordinates
    armature_obj = create_armature_from_skeleton(data)
    
    # 2. Store metadata
    armature_obj['blendrig_imported'] = True
    armature_obj['blendrig_sprite'] = data.get('sprite', '')
    armature_obj['blendrig_ppu'] = data.get('pixelsPerUnit', 100.0)
    
    # Store validation data
    armature_obj['blendrig_bone_count'] = len(data['bones'])
    bone_names = [b['name'] for b in data['bones']]
    armature_obj['blendrig_bone_names'] = json.dumps(bone_names)
    
    # 3. Create Sprite Reference Plane
    create_sprite_reference(armature_obj, data)
    
    # 4. Lock to 2D
    lock_armature_to_2d(armature_obj)
    
    print(f"✅ Imported Skeleton2D with Sprite: {data.get('sprite')}")
    return armature_obj

def create_armature_from_skeleton(skeleton_data: dict) -> bpy.types.Object:
    bones_data = skeleton_data['bones']
    sprite_name = skeleton_data.get('sprite', 'skeleton')
    
    # Create armature
    armature = bpy.data.armatures.new(name=f"{sprite_name}_Armature")
    armature_obj = bpy.data.objects.new(name=sprite_name, object_data=armature)
    
    bpy.context.collection.objects.link(armature_obj)
    bpy.context.view_layer.objects.active = armature_obj
    bpy.ops.object.mode_set(mode='EDIT')
    
    id_to_edit_bone = {}
    
    for bone_data in bones_data:
        bone_name = bone_data['name']
        
        # Use World Position if available (New Schema)
        if 'worldPosition' in bone_data:
            world_x = bone_data['worldPosition']['x']
            world_y = bone_data['worldPosition']['y']
            world_rot = bone_data.get('worldRotation', 0.0)
        else:
            # Fallback to local (Legacy) - simplistic assumption
            world_x = bone_data['restPosition']['x']
            world_y = bone_data['restPosition']['y']
            world_rot = bone_data['restRotation']

        edit_bone = armature.edit_bones.new(bone_name)
        
        # KEY FIX: Map Unity XY to Blender XY (Vertical)
        # Unity: (X, Y) -> Blender: (X, Y)
        # We assume Front View (NumPad 1) looks at XZ, but we are working in XY plane (Top View logic)
        # To make it stand up, we would map Y -> Z.
        # But let's stick to XY plane to match Unity perfectly 1:1.
        # User can press NumPad 7 (Top View) to see it correctly.
        
        head_pos = Vector((world_x, world_y, 0.0))
        edit_bone.head = head_pos
        
        # Calculate tail
        length = bone_data.get('length', 1.0)
        rot_rad = math.radians(world_rot)
        
        tail_offset = Vector((
            length * math.cos(rot_rad),
            length * math.sin(rot_rad),
            0.0
        ))
        edit_bone.tail = head_pos + tail_offset
        edit_bone.roll = 0
        
        id_to_edit_bone[bone_data['id']] = edit_bone
        
    # Set parents
    for bone_data in bones_data:
        parent_id = bone_data['parentId']
        if parent_id >= 0 and parent_id in id_to_edit_bone:
            edit_bone = id_to_edit_bone[bone_data['id']]
            edit_bone.parent = id_to_edit_bone[parent_id]
            # Important: Connect them if they are close enough? 
            # Unity bones are often disconnected visually. Keep connected=False usually safer.
            edit_bone.use_connect = False
            
    bpy.ops.object.mode_set(mode='OBJECT')
    return armature_obj

def create_sprite_reference(armature_obj, data):
    """Creates a mesh plane with the sprite texture."""
    asset_path = data.get('assetPath', '')
    if not asset_path or not os.path.exists(asset_path):
        print(f"⚠️ Sprite path not found: {asset_path}")
        return

    try:
        # Load Image
        image_name = os.path.basename(asset_path)
        if image_name in bpy.data.images:
            image = bpy.data.images[image_name]
        else:
            image = bpy.data.images.load(asset_path)
            
        # Calculate Size
        ppu = data.get('pixelsPerUnit', 100.0)
        width = image.size[0] / ppu
        height = image.size[1] / ppu
        
        # Create Plane
        bpy.ops.mesh.primitive_plane_add(size=1.0, calc_uvs=True, align='WORLD', location=(0,0,0))
        plane_obj = bpy.context.active_object
        plane_obj.name = f"{data.get('sprite')}_Visual"
        
        # Scale Plane (Plane default size is 2m, so scale by width/2)
        # Actually primitive_plane_add size=1 makes it 1x1? No, 2x2 usually.
        # Let's verify: size arg is diameter.
        # Safer to just set dimensions.
        plane_obj.dimensions = Vector((width, height, 0.0))
        
        # Position: Center of sprite is usually (0,0) in Unity if Pivot is Center.
        # If Pivot is not center, this might be offset.
        # For now assume Center pivot. (Future improvement: Export Pivot Offset)
        
        # Create Material
        mat_name = f"Mat_{data.get('sprite')}"
        if mat_name in bpy.data.materials:
            mat = bpy.data.materials[mat_name]
        else:
            mat = bpy.data.materials.new(name=mat_name)
            mat.use_nodes = True
            bsdf = mat.node_tree.nodes["Principled BSDF"]
            tex_image = mat.node_tree.nodes.new('ShaderNodeTexImage')
            tex_image.image = image
            
            # Link Color
            mat.node_tree.links.new(bsdf.inputs['Base Color'], tex_image.outputs['Color'])
            # Link Alpha
            mat.node_tree.links.new(bsdf.inputs['Alpha'], tex_image.outputs['Alpha'])
            
            # Set to Transparent
            mat.blend_method = 'BLEND'
            mat.shadow_method = 'NONE'
            
        if plane_obj.data.materials:
            plane_obj.data.materials[0] = mat
        else:
            plane_obj.data.materials.append(mat)
            
        # Parent to Armature
        plane_obj.parent = armature_obj
        
        # Apply Pivot Offset (Unity Pivot -> Center)
        # If Unity Pivot is Bottom, centerOffset.y is +Height/2. Plane should move UP.
        offset_data = data.get('centerOffset', {'x': 0.0, 'y': 0.0})
        off_x = offset_data['x']
        off_y = offset_data['y']
        
        # Move to calculated offset + background Z
        plane_obj.location = Vector((off_x, off_y, -0.01))
        
        print(f"🖼️ Created Sprite Reference: {width}x{height}m")
        
    except Exception as e:
        print(f"❌ Failed to create sprite reference: {e}")

def validate_skeleton_import(filepath: str) -> bool:
    """
    Validates if the file is a valid Skeleton2D JSON.
    """
    try:
        if not os.path.exists(filepath):
            return False
            
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
        if 'bones' not in data:
            return False
            
        return True
    except:
        return False
