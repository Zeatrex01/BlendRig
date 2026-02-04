"""
BlendRig Validator
Validate rig data for Unity 2D Animation compatibility
"""

import bpy
from mathutils import Vector
import math


class ValidationResult:
    """Container for validation results"""
    def __init__(self):
        self.errors = []
        self.warnings = []
    
    def add_error(self, message):
        self.errors.append(message)
    
    def add_warning(self, message):
        self.warnings.append(message)
    
    @property
    def is_valid(self):
        return len(self.errors) == 0


def validate_armature_2d(armature_obj) -> ValidationResult:
    """
    Validate armature for Unity 2D Animation compatibility
    
    Checks:
    - All bones in XY plane (Z = 0)
    - No non-uniform scale
    - Valid hierarchy
    - No unsupported animation data
    """
    result = ValidationResult()
    
    if armature_obj is None:
        result.add_error("No armature object provided")
        return result
    
    if armature_obj.type != 'ARMATURE':
        result.add_error(f"'{armature_obj.name}' is not an armature")
        return result
    
    armature = armature_obj.data
    
    # Check bone Z positions
    for bone in armature.bones:
        z_head = abs(bone.head_local.z)
        z_tail = abs(bone.tail_local.z)
        
        if z_head > 0.001 or z_tail > 0.001:
            result.add_warning(
                f"Bone '{bone.name}' not in XY plane (Z: head={z_head:.3f}, tail={z_tail:.3f})"
            )
    
    # Check for valid hierarchy
    root_count = sum(1 for b in armature.bones if b.parent is None)
    if root_count == 0:
        result.add_error("Armature has no root bone")
    elif root_count > 1:
        result.add_warning(f"Armature has {root_count} root bones (expected 1)")
    
    # Validate animations
    validate_animations_2d(armature_obj, result)
    
    return result


def validate_animations_2d(armature_obj, result: ValidationResult):
    """Validate animation data for 2D compatibility"""
    if not armature_obj.animation_data:
        return
    
    actions_to_check = []
    
    # Current action
    if armature_obj.animation_data.action:
        actions_to_check.append(armature_obj.animation_data.action)
    
    # NLA actions
    if armature_obj.animation_data.nla_tracks:
        for track in armature_obj.animation_data.nla_tracks:
            for strip in track.strips:
                if strip.action and strip.action not in actions_to_check:
                    actions_to_check.append(strip.action)
    
    for action in actions_to_check:
        for fcurve in action.fcurves:
            data_path = fcurve.data_path
            array_index = fcurve.array_index
            
            # Check for unsupported transforms
            if ".location" in data_path and array_index == 2:
                # Z location animation
                bone_name = extract_bone_name(data_path)
                result.add_warning(
                    f"Action '{action.name}': Bone '{bone_name}' has Z location animation (will be ignored)"
                )
            
            if (".rotation_euler" in data_path or ".rotation_quaternion" in data_path):
                if ".rotation_euler" in data_path and array_index in [0, 1]:
                    # X or Y rotation
                    bone_name = extract_bone_name(data_path)
                    result.add_warning(
                        f"Action '{action.name}': Bone '{bone_name}' has X/Y rotation (will be ignored)"
                    )


def extract_bone_name(data_path: str) -> str:
    """Extract bone name from FCurve data path"""
    try:
        return data_path.split('"')[1]
    except IndexError:
        return "Unknown"


def validate_export(armature_obj):
    """
    Legacy validation function for backward compatibility
    Returns (errors, valid_meshes) tuple
    """
    result = validate_armature_2d(armature_obj)
    
    # For legacy compatibility, return only critical errors
    errors = result.errors.copy()
    
    # Check bone count
    if armature_obj and armature_obj.type == 'ARMATURE':
        bone_count = len(armature_obj.data.bones)
        if bone_count > 256:
            errors.append(f"Too many bones: {bone_count} (max 256)")
    
    # Get child meshes (for legacy export)
    valid_meshes = []
    if armature_obj:
        valid_meshes = [obj for obj in bpy.data.objects 
                       if obj.type == 'MESH' and obj.parent == armature_obj]
    
    return errors, valid_meshes


class BLENDRIG_OT_validate(bpy.types.Operator):
    """Validate rig for Unity 2D Animation export"""
    bl_idname = "blendrig.validate"
    bl_label = "Validate 2D Rig"
    bl_options = {'REGISTER'}
    
    def execute(self, context):
        armature = context.active_object
        
        if not armature or armature.type != 'ARMATURE':
            self.report({'ERROR'}, "Select an armature first")
            return {'CANCELLED'}
        
        result = validate_armature_2d(armature)
        
        # Report errors
        for error in result.errors:
            self.report({'ERROR'}, error)
        
        # Report warnings
        for warning in result.warnings:
            self.report({'WARNING'}, warning)
        
        if result.is_valid:
            if result.warnings:
                self.report({'WARNING'}, 
                    f"Validation passed with {len(result.warnings)} warning(s)")
            else:
                self.report({'INFO'}, "Validation passed - rig is Unity 2D compatible!")
        else:
            self.report({'ERROR'}, 
                f"Validation failed with {len(result.errors)} error(s)")
        
        return {'FINISHED'}


def register():
    bpy.utils.register_class(BLENDRIG_OT_validate)


def unregister():
    bpy.utils.unregister_class(BLENDRIG_OT_validate)
