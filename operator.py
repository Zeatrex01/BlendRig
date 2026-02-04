"""
BlendRig Operator
Blender operator for exporting 2D rigs to Unity
"""

import bpy
from bpy.props import StringProperty, IntProperty, BoolProperty, FloatProperty
from bpy_extras.io_utils import ExportHelper
from .validator import validate_export
from .exporter import export_rig_2d


class BLENDRIG_OT_export(bpy.types.Operator, ExportHelper):
    """Export rigged mesh to JSON for Unity 2D Animation"""
    bl_idname = "blendrig.export"
    bl_label = "Export 2D Rig"
    bl_options = {'REGISTER', 'UNDO'}
    
    # File browser properties
    filename_ext = ".json"
    filter_glob: StringProperty(
        default="*.json",
        options={'HIDDEN'}
    )
    
    # Export settings
    fps: FloatProperty(
        name="FPS",
        description="Animation frames per second",
        default=30.0,
        min=1.0,
        max=120.0
    )
    
    export_animations: BoolProperty(
        name="Export Animations",
        description="Export animation clips",
        default=True
    )
    
    sprite_name: StringProperty(
        name="Sprite Name",
        description="Name of the sprite file in Unity (e.g., character.png)",
        default=""
    )
    
    # Legacy settings (kept for backward compatibility)
    max_bones: IntProperty(
        name="Max Bones",
        description="Maximum number of bones allowed",
        default=256,
        min=1,
        max=1024
    )
    
    max_vertices: IntProperty(
        name="Max Vertices",
        description="Maximum vertices per mesh",
        default=4096,
        min=1,
        max=65536
    )
    
    max_influences: IntProperty(
        name="Max Influences",
        description="Maximum bone influences per vertex",
        default=4,
        min=1,
        max=8
    )
    
    def draw(self, context):
        """Custom draw for export options"""
        layout = self.layout
        
        # Unity 2D Animation settings
        box = layout.box()
        box.label(text="Unity 2D Animation Settings", icon='ARMATURE_DATA')
        box.prop(self, "sprite_name")
        box.prop(self, "fps")
        box.prop(self, "export_animations")
    
    def execute(self, context):
        """Execute export operation"""
        armature = context.active_object
        
        # Validate
        errors, valid_meshes = validate_export(armature)
        
        # Filter to only blocking errors
        blocking_errors = [e for e in errors if "BLOCKING" in e or "No armature" in e]
        
        if blocking_errors:
            for error in blocking_errors:
                self.report({'ERROR'}, error)
            self.report({'ERROR'}, f"Export failed with {len(blocking_errors)} error(s).")
            return {'CANCELLED'}
        
        # Export using new 2D format
        try:
            settings = {
                'fps': self.fps,
                'export_animations': self.export_animations,
                'sprite_name': self.sprite_name
            }
            
            result = export_rig_2d(armature, self.filepath, settings)
            
            bone_count = result['bone_count']
            anim_count = result['animation_count']
            
            self.report({'INFO'}, 
                f"Exported {bone_count} bones and {anim_count} animation(s) to {self.filepath}")
            return {'FINISHED'}
            
        except Exception as e:
            self.report({'ERROR'}, f"Export failed: {str(e)}")
            import traceback
            traceback.print_exc()
            return {'CANCELLED'}
    
    def invoke(self, context, event):
        """Called when operator is invoked"""
        # Set default filename
        if context.active_object:
            self.filepath = context.active_object.name + ".json"
        
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}


def register():
    bpy.utils.register_class(BLENDRIG_OT_export)


def unregister():
    bpy.utils.unregister_class(BLENDRIG_OT_export)
