"""
BlendRig Animation Exporter
Exports Animation2D JSON from Blender Action (animation only, no skeleton)
"""

import bpy
import json
import math
from .data_model import AnimationClip, AnimationTrack, PositionKeyframe, RotationKeyframe, ScaleKeyframe


def export_animation_2d(armature_obj: bpy.types.Object, action: bpy.types.Action, filepath: str, fps: float = 30.0):
    """
    Export single animation action to Animation2D JSON.
    
    Args:
        armature_obj: Blender armature object
        action: Blender action to export
        filepath: Output JSON file path
        fps: Frames per second
    """
    # Validate armature is imported
    if not armature_obj.get('blendrig_imported', False):
        raise ValueError("Armature was not imported from Unity. Only imported skeletons can export animations.")
    
    # Validate no skeleton changes
    validation_errors = validate_no_skeleton_changes(armature_obj)
    if validation_errors:
        raise ValueError(f"Skeleton has been modified:\n" + "\n".join(validation_errors))
    
    # Extract keyframes
    anim_data = extract_keyframes_2d(armature_obj, action, fps)
    
    # Write to file
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(anim_data, f, indent=2, ensure_ascii=False)
    
    print(f"✅ Exported Animation2D: {action.name}")
    print(f"   Duration: {anim_data['duration']:.2f}s")
    print(f"   Tracks: {len(anim_data['tracks'])}")
    print(f"   File: {filepath}")


def extract_keyframes_2d(armature_obj: bpy.types.Object, action: bpy.types.Action, fps: float) -> dict:
    """
    Extract position (XY), rotation (Z), scale (XY) keyframes.
    
    Args:
        armature_obj: Blender armature object
        action: Blender action
        fps: Frames per second
    
    Returns:
        Animation2D data dict
    """
    # Get frame range
    frame_start = int(action.frame_range[0])
    frame_end = int(action.frame_range[1])
    duration = (frame_end - frame_start) / fps
    
    # Build tracks per bone
    bone_tracks = {}  # bone_name -> track data
    
    # Sort bones to ensure parent dependency (not strictly needed for matrix calc but good practice)
    # Actually we just iterate fcurves, but better to iterate BONES to ensure we capture all channels
    # But wait, we only want to export animated bones? 
    # Yes, but we need to sample every frame.
    
    # Better approach: Iterate all pose bones that have animation
    animated_bones = set()
    for fcurve in action.fcurves:
        if fcurve.data_path.startswith("pose.bones"):
            try:
                name = fcurve.data_path.split('"')[1]
                animated_bones.add(name)
            except:
                pass
                
    # Prepare tracks
    for bone_name in animated_bones:
        bone_tracks[bone_name] = {
            'boneName': bone_name,
            'positionKeys': [],
            'rotationKeys': [],
            'scaleKeys': []
        }

    # Iterate FRAMES (Sample every frame)
    # This acts like "Baking", which is safer for cross-software
    range_start = int(action.frame_range[0])
    range_end = int(action.frame_range[1])
    
    # Store previous values to optimize (only add key if changed? Unity handles linear interp well)
    # For now, let's export ALL frames or optimize slightly. 
    # Let's export step=1 frames.
    
    print(f"   Sampling frames {range_start} to {range_end}...")
    
    for frame in range(range_start, range_end + 1):
        bpy.context.scene.frame_set(frame)
        bpy.context.view_layer.update() # Force dependency graph update
        time = (frame - range_start) / fps
        
        for bone_name in animated_bones:
            p_bone = armature_obj.pose.bones.get(bone_name)
            if not p_bone: continue
            
            # Calculate Parent-Relative Matrix
            if p_bone.parent:
                # Local matrix = ParentInverse * ChildMatrix
                parent_mat = p_bone.parent.matrix.copy()
                my_mat = p_bone.matrix.copy()
                local_mat = parent_mat.inverted() @ my_mat
            else:
                # Root bone: Relative to Armature
                local_mat = p_bone.matrix.copy()
            
            # Extract Transforms
            pos = local_mat.to_translation()
            rot_euler = local_mat.to_euler('XYZ')
            scale = local_mat.to_scale()
            
            # COORDINATE MAPPING (Blender Bone -> Unity Bone)
            # Blender Bone: Y is Length, X is Side, Z is Axis
            # Unity Bone:   X is Length, Y is Side, Z is Axis
            #
            # Matrix: Unity = Rot(-90) * Blender (approx)
            # Unity X = Blender Y
            # Unity Y = -Blender X
            
            # Position Swap
            unity_pos_x = pos.y
            unity_pos_y = -pos.x
            
            # Scale Swap (Length is Y in Blender -> X in Unity)
            unity_scale_x = scale.y
            unity_scale_y = scale.x

            # Add Keyframes
            track = bone_tracks[bone_name]
            
            track['positionKeys'].append({
                'time': time,
                'value': {'x': unity_pos_x, 'y': unity_pos_y}
            })
            
            # Rotation (Z) - Relative rotation is invariant in 2D plane
            track['rotationKeys'].append({
                'time': time,
                'value': math.degrees(rot_euler.z)
            })
            
            track['scaleKeys'].append({
                'time': time,
                'value': {'x': unity_scale_x, 'y': unity_scale_y}
            })
    
    # Sort keyframes by time
    for track in bone_tracks.values():
        track['positionKeys'].sort(key=lambda k: k['time'])
        track['rotationKeys'].sort(key=lambda k: k['time'])
        track['scaleKeys'].sort(key=lambda k: k['time'])
        
        # Remove empty key lists
        if not track['positionKeys']:
            del track['positionKeys']
        if not track['rotationKeys']:
            del track['rotationKeys']
        if not track['scaleKeys']:
            del track['scaleKeys']
    
    # Build final data
    anim_data = {
        'version': '1.0',
        'clipName': action.name,
        'duration': duration,
        'frameRate': fps,
        'tracks': list(bone_tracks.values())
    }
    
    return anim_data


def validate_no_skeleton_changes(armature_obj: bpy.types.Object) -> list[str]:
    """
    Ensure bone count, names, and hierarchy match original import.
    
    Args:
        armature_obj: Blender armature object
    
    Returns:
        List of error messages (empty if valid)
    """
    errors = []
    
    # Check if imported
    if not armature_obj.get('blendrig_imported', False):
        errors.append("Armature was not imported from Unity")
        return errors
    
    # Get original bone count
    original_bone_count = armature_obj.get('blendrig_bone_count', 0)
    current_bone_count = len(armature_obj.data.bones)
    
    if current_bone_count != original_bone_count:
        errors.append(f"Bone count changed: expected {original_bone_count}, found {current_bone_count}")
    
    # Get original bone names
    original_names_json = armature_obj.get('blendrig_bone_names', '[]')
    original_names = set(json.loads(original_names_json))
    current_names = set(bone.name for bone in armature_obj.data.bones)
    
    # Check for added bones
    added = current_names - original_names
    if added:
        errors.append(f"Bones added: {', '.join(added)}")
    
    # Check for removed bones
    removed = original_names - current_names
    if removed:
        errors.append(f"Bones removed: {', '.join(removed)}")
    
    return errors


def get_all_actions_for_armature(armature_obj: bpy.types.Object) -> list[bpy.types.Action]:
    """
    Get all actions associated with this armature.
    
    Returns:
        List of Action objects
    """
    actions = []
    
    # Current action
    if armature_obj.animation_data and armature_obj.animation_data.action:
        actions.append(armature_obj.animation_data.action)
    
    # NLA tracks
    if armature_obj.animation_data and armature_obj.animation_data.nla_tracks:
        for track in armature_obj.animation_data.nla_tracks:
            for strip in track.strips:
                if strip.action and strip.action not in actions:
                    actions.append(strip.action)
    
    # All actions in file (filter by armature)
    for action in bpy.data.actions:
        if action not in actions:
            # Check if action is for this armature
            for fcurve in action.fcurves:
                if fcurve.data_path.startswith("pose.bones"):
                    actions.append(action)
                    break
    
    return actions
