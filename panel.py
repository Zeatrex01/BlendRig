"""
BlendRig UI Panel
Comprehensive panel for 2D sprite rig authoring
"""

import bpy


class BLENDRIG_PT_main(bpy.types.Panel):
    """Main BlendRig panel"""
    bl_label = "BlendRig 2D"
    bl_idname = "BLENDRIG_PT_main"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'BlendRig'
    
    def draw(self, context):
        layout = self.layout
        scene = context.scene


class BLENDRIG_PT_import(bpy.types.Panel):
    """Import skeleton from Unity panel"""
    bl_label = "1. Import Skeleton from Unity"
    bl_idname = "BLENDRIG_PT_import"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'BlendRig'
    bl_parent_id = "BLENDRIG_PT_main"
    
    def draw(self, context):
        layout = self.layout
        
        # Import button
        col = layout.column(align=True)
        col.operator("blendrig.import_skeleton", text="Import Skeleton2D JSON", icon='IMPORT')
        
        # Show imported skeleton info
        obj = context.active_object
        if obj and obj.type == 'ARMATURE' and obj.get('blendrig_imported', False):
            box = layout.box()
            box.label(text=f"✅ Imported: {obj.get('blendrig_sprite', 'Unknown')}", icon='CHECKMARK')
            box.label(text=f"Bones: {obj.get('blendrig_bone_count', 0)}")
            box.label(text=f"PPU: {obj.get('blendrig_ppu', 100):.0f}")


class BLENDRIG_PT_animate(bpy.types.Panel):
    """Animation authoring panel"""
    bl_label = "2. Animate in Blender"
    bl_idname = "BLENDRIG_PT_animate"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'BlendRig'
    bl_parent_id = "BLENDRIG_PT_main"
    
    def draw(self, context):
        layout = self.layout
        obj = context.active_object
        
        if not obj or obj.type != 'ARMATURE':
            box = layout.box()
            box.label(text="Select imported armature", icon='INFO')
            return
        
        # Check if imported
        if not obj.get('blendrig_imported', False):
            box = layout.box()
            box.label(text="⚠️ Not imported from Unity", icon='ERROR')
            box.label(text="Import skeleton first")
            return
        
        # Show armature info
        box = layout.box()
        box.label(text=f"Armature: {obj.name}", icon='ARMATURE_DATA')
        box.label(text=f"Bones: {len(obj.data.bones)}")
        
        layout.separator()
        
        # Animation info
        layout.label(text="Use Blender Timeline to animate", icon='TIME')
        layout.label(text="Only XY position, Z rotation")
        
        if obj.animation_data and obj.animation_data.action:
            box = layout.box()
            box.label(text=f"Current Action: {obj.animation_data.action.name}", icon='ACTION')
        else:
            layout.label(text="No active action", icon='INFO')





class BLENDRIG_PT_export(bpy.types.Panel):
    """Export panel"""
    bl_label = "3. Export Animation to Unity"
    bl_idname = "BLENDRIG_PT_export"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'BlendRig'
    bl_parent_id = "BLENDRIG_PT_main"
    
    def draw(self, context):
        layout = self.layout
        obj = context.active_object
        
        # Validation button
        col = layout.column(align=True)
        col.operator("blendrig.validate_skeleton", text="Validate Skeleton", icon='CHECKMARK')
        
        layout.separator()
        
        # Export button
        can_export = obj and obj.type == 'ARMATURE' and obj.get('blendrig_imported', False)
        col = layout.column(align=True)
        col.enabled = can_export
        col.operator("blendrig.export_animation", text="Export Animation2D", icon='EXPORT')
        
        if not can_export:
            box = layout.box()
            if not obj or obj.type != 'ARMATURE':
                box.label(text="Select armature to export", icon='INFO')
            else:
                box.label(text="⚠️ Armature not imported", icon='ERROR')


def register():
    bpy.utils.register_class(BLENDRIG_PT_main)
    bpy.utils.register_class(BLENDRIG_PT_import)
    bpy.utils.register_class(BLENDRIG_PT_animate)
    bpy.utils.register_class(BLENDRIG_PT_export)


def unregister():
    bpy.utils.unregister_class(BLENDRIG_PT_export)
    bpy.utils.unregister_class(BLENDRIG_PT_animate)
    bpy.utils.unregister_class(BLENDRIG_PT_import)
    bpy.utils.unregister_class(BLENDRIG_PT_main)
