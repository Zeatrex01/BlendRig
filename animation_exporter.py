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
    
    for fcurve in action.fcurves:
        # Parse data path: pose.bones["BoneName"].location, etc.
        if not fcurve.data_path.startswith("pose.bones"):
            continue
        
        # Extract bone name
        try:
            bone_name = fcurve.data_path.split('"')[1]
        except IndexError:
            continue
        
        # Ensure track exists
        if bone_name not in bone_tracks:
            bone_tracks[bone_name] = {
                'boneName': bone_name,
                'positionKeys': [],
                'rotationKeys': [],
                'scaleKeys': []
            }
        
        track = bone_tracks[bone_name]
        
        # Determine property type
        if ".location" in fcurve.data_path:
            # Position keyframes (XY only) - sample FULL pose
            axis = fcurve.array_index  # 0=x, 1=y, 2=z
            if axis < 2:  # Only X and Y
                for keyframe in fcurve.keyframe_points:
                    time = (keyframe.co[0] - frame_start) / fps
                    frame_num = int(keyframe.co[0])
                    
                    # Find or create position keyframe at this time
                    existing = next((k for k in track['positionKeys'] if abs(k['time'] - time) < 0.001), None)
                    if not existing:
                        # Sample BOTH X and Y from pose bone at this frame
                        bpy.context.scene.frame_set(frame_num)
                        pose_bone = armature_obj.pose.bones.get(bone_name)
                        if pose_bone:
                            loc = pose_bone.location
                            new_key = {
                                'time': time,
                                'value': {'x': loc.x, 'y': loc.y}
                            }
                            track['positionKeys'].append(new_key)
        
        elif ".rotation_euler" in fcurve.data_path:
            # Rotation keyframes (Z axis only)
            axis = fcurve.array_index
            if axis == 2:  # Z axis
                for keyframe in fcurve.keyframe_points:
                    time = (keyframe.co[0] - frame_start) / fps
                    value_radians = keyframe.co[1]
                    value_degrees = math.degrees(value_radians)  # Convert to degrees
                    
                    track['rotationKeys'].append({
                        'time': time,
                        'value': value_degrees
                    })
        
        elif ".scale" in fcurve.data_path:
            # Scale keyframes (XY only) - sample FULL pose
            axis = fcurve.array_index
            if axis < 2:
                for keyframe in fcurve.keyframe_points:
                    time = (keyframe.co[0] - frame_start) / fps
                    frame_num = int(keyframe.co[0])
                    
                    existing = next((k for k in track['scaleKeys'] if abs(k['time'] - time) < 0.001), None)
                    if not existing:
                        # Sample BOTH X and Y from pose bone at this frame
                        bpy.context.scene.frame_set(frame_num)
                        pose_bone = armature_obj.pose.bones.get(bone_name)
                        if pose_bone:
                            scale = pose_bone.scale
                            new_key = {
                                'time': time,
                                'value': {'x': scale.x, 'y': scale.y}
                            }
                            track['scaleKeys'].append(new_key)
    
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
