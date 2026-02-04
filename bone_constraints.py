"""
BlendRig Bone Constraints
Enforce 2D-only bone transforms for Unity compatibility
"""

import bpy
from bpy.app.handlers import persistent




def lock_armature_to_2d(armature_obj: bpy.types.Object):
    """
    Apply 2D constraints to imported armature.
    Locks Z location, X/Y rotation for all pose bones.
    
    Args:
        armature_obj: Blender armature object
    """
    # Set 2D mode flag
    armature_obj["blendrig_2d_mode"] = True
    
    # Switch to pose mode
    bpy.context.view_layer.objects.active = armature_obj
    bpy.ops.object.mode_set(mode='POSE')
    
    # Lock all pose bones
    for pose_bone in armature_obj.pose.bones:
        # Lock Z location
        pose_bone.lock_location[2] = True
        
        # Lock X and Y rotation (only Z allowed)
        pose_bone.lock_rotation[0] = True
        pose_bone.lock_rotation[1] = True
        
        # Optionally lock scale Z
        pose_bone.lock_scale[2] = True
    
    bpy.ops.object.mode_set(mode='OBJECT')
    print(f"🔒 Locked armature '{armature_obj.name}' to 2D")


def prevent_bone_editing(armature_obj: bpy.types.Object):
    """
    Mark armature as read-only to prevent bone structure changes.
    This is a soft lock using custom properties.
    
    Args:
        armature_obj: Blender armature object
    """
    armature_obj["blendrig_locked"] = True
    print(f"🔒 Marked armature '{armature_obj.name}' as locked")


# Callback to enforce 2D constraints on bone transforms
@persistent
def enforce_2d_constraints(scene):
    """Enforce 2D constraints on all BlendRig armatures"""
    for obj in scene.objects:
        if obj.type != 'ARMATURE':
            continue
        if not obj.get("blendrig_2d_mode"):
            continue
        
        # Only constrain in pose mode
        if obj.mode != 'POSE':
            continue
        
        for pose_bone in obj.pose.bones:
            # Lock Z position
            pose_bone.location.z = 0
            
            # Lock X and Y rotation (only Z allowed)
            if pose_bone.rotation_mode == 'QUATERNION':
                # Convert to euler, zero X/Y, convert back
                euler = pose_bone.rotation_quaternion.to_euler('XYZ')
                euler.x = 0
                euler.y = 0
                pose_bone.rotation_quaternion = euler.to_quaternion()
            elif pose_bone.rotation_mode == 'XYZ':
                pose_bone.rotation_euler.x = 0
                pose_bone.rotation_euler.y = 0



class BLENDRIG_OT_add_bone(bpy.types.Operator):
    """Add a new 2D bone to the rig"""
    bl_idname = "blendrig.add_bone"
    bl_label = "Add 2D Bone"
    bl_options = {'REGISTER', 'UNDO'}
    
    bone_name: bpy.props.StringProperty(
        name="Bone Name",
        default="Bone"
    )
    
    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self)
    
    def execute(self, context):
        armature = context.active_object
        
        if not armature or armature.type != 'ARMATURE':
            self.report({'ERROR'}, "Select an armature first")
            return {'CANCELLED'}
        
        # Enter edit mode
        bpy.ops.object.mode_set(mode='EDIT')
        
        # Get selected bone as parent
        selected = context.selected_bones
        parent_bone = selected[0] if selected else None
        
        # Create new bone
        new_bone = armature.data.edit_bones.new(self.bone_name)
        
        if parent_bone:
            # Position at parent's tail
            new_bone.head = parent_bone.tail
            new_bone.tail = (parent_bone.tail[0], parent_bone.tail[1] + 0.3, 0)
            new_bone.parent = parent_bone
        else:
            new_bone.head = (0, 0, 0)
            new_bone.tail = (0, 0.3, 0)
        
        # Force Z = 0 (2D plane)
        new_bone.head.z = 0
        new_bone.tail.z = 0
        
        bpy.ops.object.mode_set(mode='POSE')
        
        self.report({'INFO'}, f"Added bone: {self.bone_name}")
        return {'FINISHED'}


class BLENDRIG_OT_lock_to_2d(bpy.types.Operator):
    """Lock selected bones to 2D plane"""
    bl_idname = "blendrig.lock_to_2d"
    bl_label = "Lock to 2D"
    bl_options = {'REGISTER', 'UNDO'}
    
    def execute(self, context):
        armature = context.active_object
        
        if not armature or armature.type != 'ARMATURE':
            self.report({'ERROR'}, "Select an armature first")
            return {'CANCELLED'}
        
        # Set 2D mode flag
        armature["blendrig_2d_mode"] = True
        
        # Lock transform channels in pose mode
        if armature.mode == 'POSE':
            for bone in context.selected_pose_bones:
                # Lock Z location
                bone.lock_location[2] = True
                # Lock X and Y rotation
                bone.lock_rotation[0] = True
                bone.lock_rotation[1] = True
        
        self.report({'INFO'}, "Bones locked to 2D plane")
        return {'FINISHED'}


class BLENDRIG_OT_flatten_bones(bpy.types.Operator):
    """Flatten all bones to Z=0"""
    bl_idname = "blendrig.flatten_bones"
    bl_label = "Flatten Bones to 2D"
    bl_options = {'REGISTER', 'UNDO'}
    
    def execute(self, context):
        armature = context.active_object
        
        if not armature or armature.type != 'ARMATURE':
            self.report({'ERROR'}, "Select an armature first")
            return {'CANCELLED'}
        
        bpy.ops.object.mode_set(mode='EDIT')
        
        for bone in armature.data.edit_bones:
            # Zero out Z position
            bone.head.z = 0
            bone.tail.z = 0
            
            # Zero out X/Y roll
            bone.roll = 0
        
        bpy.ops.object.mode_set(mode='OBJECT')
        
        self.report({'INFO'}, "All bones flattened to 2D")
        return {'FINISHED'}


def register():
    bpy.utils.register_class(BLENDRIG_OT_add_bone)
    bpy.utils.register_class(BLENDRIG_OT_lock_to_2d)
    bpy.utils.register_class(BLENDRIG_OT_flatten_bones)
    
    # Add frame change handler for 2D constraint enforcement
    if enforce_2d_constraints not in bpy.app.handlers.frame_change_post:
        bpy.app.handlers.frame_change_post.append(enforce_2d_constraints)


def unregister():
    if enforce_2d_constraints in bpy.app.handlers.frame_change_post:
        bpy.app.handlers.frame_change_post.remove(enforce_2d_constraints)
    
    bpy.utils.unregister_class(BLENDRIG_OT_flatten_bones)
    bpy.utils.unregister_class(BLENDRIG_OT_lock_to_2d)
    bpy.utils.unregister_class(BLENDRIG_OT_add_bone)
