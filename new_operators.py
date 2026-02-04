"""
BlendRig Operators
New operators for Skeleton2D import and Animation2D export
"""

import bpy
from bpy.props import StringProperty, FloatProperty
from bpy_extras.io_utils import ImportHelper, ExportHelper
from .skeleton_importer import import_skeleton_2d, validate_skeleton_import
from .animation_exporter import export_animation_2d, validate_no_skeleton_changes, get_all_actions_for_armature
import json


class BLENDRIG_OT_import_skeleton(bpy.types.Operator, ImportHelper):
    """Import Skeleton2D from Unity"""
    bl_idname = "blendrig.import_skeleton"
    bl_label = "Import Skeleton2D"
    bl_options = {'REGISTER', 'UNDO'}
    
    filename_ext = ".json"
    filter_glob: StringProperty(
        default="*.json",
        options={'HIDDEN'}
    )
    
    def execute(self, context):
        try:
            # Load and validate JSON
            with open(self.filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Validate
            errors = validate_skeleton_import(data)
            if errors:
                for error in errors:
                    self.report({'ERROR'}, error)
                return {'CANCELLED'}
            
            # Import
            armature_obj = import_skeleton_2d(self.filepath)
            
            # Select the imported armature
            bpy.context.view_layer.objects.active = armature_obj
            armature_obj.select_set(True)
            
            self.report({'INFO'}, f"✅ Imported skeleton: {data.get('sprite')}")
            return {'FINISHED'}
            
        except Exception as e:
            self.report({'ERROR'}, f"Import failed: {str(e)}")
            import traceback
            traceback.print_exc()
            return {'CANCELLED'}


class BLENDRIG_OT_export_animation(bpy.types.Operator, ExportHelper):
    """Export Animation2D to Unity"""
    bl_idname = "blendrig.export_animation"
    bl_label = "Export Animation2D"
    bl_options = {'REGISTER', 'UNDO'}
    
    filename_ext = ".json"
    filter_glob: StringProperty(
        default="*.json",
        options={'HIDDEN'}
    )
    
    fps: FloatProperty(
        name="FPS",
        description="Animation frames per second",
        default=30.0,
        min=1.0,
        max=120.0
    )
    
    def draw(self, context):
        layout = self.layout
        layout.prop(self, "fps")
    
    def execute(self, context):
        armature = context.active_object
        
        if not armature or armature.type != 'ARMATURE':
            self.report({'ERROR'}, "Select an armature")
            return {'CANCELLED'}
        
        # Check if imported
        if not armature.get('blendrig_imported', False):
            self.report({'ERROR'}, "Armature was not imported from Unity")
            return {'CANCELLED'}
        
        # Validate no skeleton changes
        errors = validate_no_skeleton_changes(armature)
        if errors:
            for error in errors:
                self.report({'ERROR'}, error)
            return {'CANCELLED'}
        
        # Get current action
        if not armature.animation_data or not armature.animation_data.action:
            self.report({'ERROR'}, "No active animation action")
            return {'CANCELLED'}
        
        action = armature.animation_data.action
        
        try:
            # Export
            export_animation_2d(armature, action, self.filepath, self.fps)
            
            self.report({'INFO'}, f"✅ Exported animation: {action.name}")
            return {'FINISHED'}
            
        except Exception as e:
            self.report({'ERROR'}, f"Export failed: {str(e)}")
            import traceback
            traceback.print_exc()
            return {'CANCELLED'}
    
    def invoke(self, context, event):
        # Set default filename from action name
        if context.active_object and context.active_object.animation_data:
            action = context.active_object.animation_data.action
            if action:
                self.filepath = action.name + ".json"
        
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}


class BLENDRIG_OT_validate_skeleton(bpy.types.Operator):
    """Validate skeleton for export"""
    bl_idname = "blendrig.validate_skeleton"
    bl_label = "Validate Skeleton"
    bl_options = {'REGISTER'}
    
    def execute(self, context):
        armature = context.active_object
        
        if not armature or armature.type != 'ARMATURE':
            self.report({'ERROR'}, "Select an armature")
            return {'CANCELLED'}
        
        # Check if imported
        if not armature.get('blendrig_imported', False):
            self.report({'WARNING'}, "Armature was not imported from Unity")
        
        # Validate no changes
        errors = validate_no_skeleton_changes(armature)
        if errors:
            self.report({'ERROR'}, "Validation failed:")
            for error in errors:
                self.report({'ERROR'}, f"  {error}")
            return {'CANCELLED'}
        
        self.report({'INFO'}, "✅ Skeleton is valid for export")
        return {'FINISHED'}


def register():
    bpy.utils.register_class(BLENDRIG_OT_import_skeleton)
    bpy.utils.register_class(BLENDRIG_OT_export_animation)
    bpy.utils.register_class(BLENDRIG_OT_validate_skeleton)


def unregister():
    bpy.utils.unregister_class(BLENDRIG_OT_validate_skeleton)
    bpy.utils.unregister_class(BLENDRIG_OT_export_animation)
    bpy.utils.unregister_class(BLENDRIG_OT_import_skeleton)
