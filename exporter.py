"""
BlendRig Exporter (V2 - Unity 2D Animation)
Convert Blender armature + animations to JSON for Unity 2D Animation package
"""

import bpy
import json
import math
from mathutils import Vector, Euler, Matrix
from .data_model import (
    RigBone2D, AnimationClip, AnimationTrack,
    PositionKeyframe, RotationKeyframe, ScaleKeyframe
)


def extract_skeleton_2d(armature_obj) -> list[RigBone2D]:
    """
    Extract skeleton as 2D bones (XY position, Z rotation)
    
    Args:
        armature_obj: Blender armature object
    
    Returns:
        List of RigBone2D
    """
    bones = []
    bone_name_to_index = {}
    
    # First pass: build name to index map
    for i, bone in enumerate(armature_obj.data.bones):
        bone_name_to_index[bone.name] = i
    
    # Second pass: create bone data
    for bone in armature_obj.data.bones:
        # Get local transform relative to parent
        if bone.parent:
            # Local matrix relative to parent
            parent_matrix = bone.parent.matrix_local
            local_matrix = parent_matrix.inverted() @ bone.matrix_local
        else:
            local_matrix = bone.matrix_local
        
        # Decompose
        pos, rot_quat, scale = local_matrix.decompose()
        
        # Convert to Euler and get Z rotation
        rot_euler = rot_quat.to_euler('XYZ')
        z_rotation = rot_euler.z  # Keep in radians
        
        # Get parent index
        parent_id = bone_name_to_index.get(bone.parent.name, -1) if bone.parent else -1
        
        bones.append(RigBone2D(
            name=bone.name,
            parent_id=parent_id,
            position=(pos.x, pos.y),  # 2D: only x, y
            rotation=z_rotation,
            length=bone.length
        ))
    
    return bones


def extract_animations(armature_obj, fps: float = 30.0) -> list[AnimationClip]:
    """
    Extract all animations from armature's actions
    
    Args:
        armature_obj: Blender armature object
        fps: Frames per second
    
    Returns:
        List of AnimationClip
    """
    clips = []
    
    # Get all actions that belong to this armature
    if not armature_obj.animation_data:
        return clips
    
    # Collect all actions
    actions = []
    
    # Current action
    if armature_obj.animation_data.action:
        actions.append(armature_obj.animation_data.action)
    
    # NLA tracks
    if armature_obj.animation_data.nla_tracks:
        for track in armature_obj.animation_data.nla_tracks:
            for strip in track.strips:
                if strip.action and strip.action not in actions:
                    actions.append(strip.action)
    
    # All actions in blend file (filter by armature)
    for action in bpy.data.actions:
        if action not in actions:
            # Check if action is for this armature
            for fcurve in action.fcurves:
                if fcurve.data_path.startswith("pose.bones"):
                    actions.append(action)
                    break
    
    for action in actions:
        clip = extract_single_animation(armature_obj, action, fps)
        if clip:
            clips.append(clip)
    
    return clips


def extract_single_animation(armature_obj, action, fps: float) -> AnimationClip:
    """
    Extract a single animation action
    
    Args:
        armature_obj: Blender armature object
        action: Blender action
        fps: Frames per second
    
    Returns:
        AnimationClip
    """
    # Get frame range
    frame_start = int(action.frame_range[0])
    frame_end = int(action.frame_range[1])
    duration = (frame_end - frame_start) / fps
    
    # Build tracks per bone
    bone_tracks = {}  # bone_name -> AnimationTrack
    
    for fcurve in action.fcurves:
        # Parse data path: "pose.bones["BoneName"].location" etc.
        if not fcurve.data_path.startswith("pose.bones"):
            continue
        
        # Extract bone name
        try:
            bone_name = fcurve.data_path.split('"')[1]
        except IndexError:
            continue
        
        # Ensure track exists
        if bone_name not in bone_tracks:
            bone_tracks[bone_name] = AnimationTrack(bone=bone_name)
        
        track = bone_tracks[bone_name]
        
        # Determine property type
        if ".location" in fcurve.data_path:
            # Position keyframes
            axis = fcurve.array_index  # 0=x, 1=y, 2=z
            if axis < 2:  # Only x and y for 2D
                for keyframe in fcurve.keyframe_points:
                    time = (keyframe.co[0] - frame_start) / fps
                    value = keyframe.co[1]
                    
                    # Find or create position keyframe at this time
                    existing = next((k for k in track.position_keys if abs(k.time - time) < 0.001), None)
                    if existing:
                        # Update the appropriate axis
                        if axis == 0:
                            existing.value = (value, existing.value[1])
                        else:
                            existing.value = (existing.value[0], value)
                    else:
                        # Create new keyframe
                        if axis == 0:
                            track.position_keys.append(PositionKeyframe(time=time, value=(value, 0.0)))
                        else:
                            track.position_keys.append(PositionKeyframe(time=time, value=(0.0, value)))
        
        elif ".rotation_euler" in fcurve.data_path or ".rotation_quaternion" in fcurve.data_path:
            # Rotation keyframes (Z axis only for 2D)
            axis = fcurve.array_index
            
            # For quaternion, we need to sample
            if ".rotation_quaternion" in fcurve.data_path:
                # Sample the entire animation and convert
                for frame in range(frame_start, frame_end + 1):
                    time = (frame - frame_start) / fps
                    
                    # Set frame and get pose bone rotation
                    bpy.context.scene.frame_set(frame)
                    pose_bone = armature_obj.pose.bones.get(bone_name)
                    if pose_bone:
                        euler = pose_bone.rotation_quaternion.to_euler('XYZ')
                        z_rot = euler.z
                        
                        # Add keyframe if not exists
                        if not any(abs(k.time - time) < 0.001 for k in track.rotation_keys):
                            track.rotation_keys.append(RotationKeyframe(time=time, value=z_rot))
            else:
                # Euler rotation
                if axis == 2:  # Z axis
                    for keyframe in fcurve.keyframe_points:
                        time = (keyframe.co[0] - frame_start) / fps
                        value = keyframe.co[1]  # Already in radians
                        track.rotation_keys.append(RotationKeyframe(time=time, value=value))
        
        elif ".scale" in fcurve.data_path:
            # Scale keyframes
            axis = fcurve.array_index
            if axis < 2:  # Only x and y for 2D
                for keyframe in fcurve.keyframe_points:
                    time = (keyframe.co[0] - frame_start) / fps
                    value = keyframe.co[1]
                    
                    existing = next((k for k in track.scale_keys if abs(k.time - time) < 0.001), None)
                    if existing:
                        if axis == 0:
                            existing.value = (value, existing.value[1])
                        else:
                            existing.value = (existing.value[0], value)
                    else:
                        if axis == 0:
                            track.scale_keys.append(ScaleKeyframe(time=time, value=(value, 1.0)))
                        else:
                            track.scale_keys.append(ScaleKeyframe(time=time, value=(1.0, value)))
    
    # Sort keyframes by time
    for track in bone_tracks.values():
        track.position_keys.sort(key=lambda k: k.time)
        track.rotation_keys.sort(key=lambda k: k.time)
        track.scale_keys.sort(key=lambda k: k.time)
    
    return AnimationClip(
        name=action.name,
        fps=fps,
        duration=duration,
        tracks=list(bone_tracks.values())
    )


def export_rig_2d(armature_obj, filepath: str, settings: dict = None):
    """
    Export armature and animations to JSON for Unity 2D Animation
    
    Args:
        armature_obj: Blender armature object
        filepath: Output JSON file path
        settings: Optional export settings
    """
    if settings is None:
        settings = {}
    
    fps = settings.get('fps', 30.0)
    export_animations = settings.get('export_animations', True)
    sprite_name = settings.get('sprite_name', '')
    
    # Extract skeleton
    bones = extract_skeleton_2d(armature_obj)
    
    # Extract animations
    animations = []
    if export_animations:
        animations = extract_animations(armature_obj, fps)
    
    # Build JSON data
    data = {
        "sprite": sprite_name,
        "bones": [bone.to_dict() for bone in bones],
        "animations": [anim.to_dict() for anim in animations]
    }
    
    # Write to file
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    return {
        "bone_count": len(bones),
        "animation_count": len(animations)
    }


# Keep legacy export function
def export_rig(armature_obj, filepath: str, settings: dict = None):
    """Legacy 3D export (for backward compatibility)"""
    from .data_model import RigBone, RigSkeleton, RigMesh
    
    if settings is None:
        settings = {}
    
    max_influences = settings.get('max_influences', 4)
    
    # Extract skeleton (old format)
    bones = []
    for bone in armature_obj.data.bones:
        matrix = bone.matrix_local
        pos, rot_quat, scale = matrix.decompose()
        rot = rot_quat.to_euler('XYZ')
        
        bones.append(RigBone(
            name=bone.name,
            parent=bone.parent.name if bone.parent else None,
            position=(pos.x, pos.y, pos.z),
            rotation=(rot.x, rot.y, rot.z),
            scale=(scale.x, scale.y, scale.z)
        ))
    
    skeleton = RigSkeleton(bones=bones)
    
    # Extract meshes
    mesh_objects = [obj for obj in bpy.data.objects 
                    if obj.type == 'MESH' and obj.parent == armature_obj]
    
    meshes = []
    for mesh_obj in mesh_objects:
        mesh = mesh_obj.data
        vertices = [(v.co.x, v.co.y, v.co.z) for v in mesh.vertices]
        
        mesh.calc_loop_triangles()
        triangles = [(tri.vertices[0], tri.vertices[1], tri.vertices[2]) 
                     for tri in mesh.loop_triangles]
        
        uvs = []
        if mesh.uv_layers.active:
            uv_layer = mesh.uv_layers.active.data
            for vertex_index in range(len(mesh.vertices)):
                uv_found = False
                for loop in mesh.loops:
                    if loop.vertex_index == vertex_index:
                        uvs.append((uv_layer[loop.index].uv.x, uv_layer[loop.index].uv.y))
                        uv_found = True
                        break
                if not uv_found:
                    uvs.append((0.0, 0.0))
        else:
            uvs = [(0.0, 0.0)] * len(vertices)
        
        weights = []
        for vertex in mesh.vertices:
            vertex_weights = {}
            for group in vertex.groups:
                bone_name = mesh_obj.vertex_groups[group.group].name
                vertex_weights[bone_name] = group.weight
            
            if len(vertex_weights) > max_influences:
                sorted_weights = sorted(vertex_weights.items(), key=lambda x: x[1], reverse=True)
                vertex_weights = dict(sorted_weights[:max_influences])
                total = sum(vertex_weights.values())
                if total > 0:
                    vertex_weights = {bone: weight/total for bone, weight in vertex_weights.items()}
            
            weights.append(vertex_weights)
        
        meshes.append(RigMesh(
            name=mesh_obj.name,
            vertices=vertices,
            triangles=triangles,
            uvs=uvs,
            weights=weights
        ))
    
    data = {
        "metadata": {
            "version": "1.0",
            "exporter": "BlendRig",
            "blender_version": bpy.app.version_string,
            "armature_name": armature_obj.name
        },
        "skeleton": skeleton.to_dict(),
        "meshes": [mesh.to_dict() for mesh in meshes]
    }
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, sort_keys=True, ensure_ascii=False)
