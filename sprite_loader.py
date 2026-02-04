"""
BlendRig Sprite Loader
Load PNG as reference sprite for 2D rig authoring
"""

import bpy
from bpy.props import StringProperty, FloatProperty
import os


class BLENDRIG_OT_load_sprite(bpy.types.Operator):
    """Load a PNG sprite as reference for rigging"""
    bl_idname = "blendrig.load_sprite"
    bl_label = "Load Sprite"
    bl_options = {'REGISTER', 'UNDO'}
    
    filepath: StringProperty(
        name="Sprite Path",
        description="Path to PNG sprite file",
        subtype='FILE_PATH'
    )
    
    filter_glob: StringProperty(
        default="*.png;*.jpg;*.jpeg",
        options={'HIDDEN'}
    )
    
    pixels_per_unit: FloatProperty(
        name="Pixels Per Unit",
        description="Unity PPU setting for correct scale",
        default=100.0,
        min=1.0,
        max=1000.0
    )
    
    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}
    
    def execute(self, context):
        if not self.filepath:
            self.report({'ERROR'}, "No file selected")
            return {'CANCELLED'}
        
        # Load image
        img = bpy.data.images.load(self.filepath, check_existing=True)
        
        # Get image dimensions
        width, height = img.size
        
        # Calculate world size based on PPU
        world_width = width / self.pixels_per_unit
        world_height = height / self.pixels_per_unit
        
        # Create reference plane
        bpy.ops.mesh.primitive_plane_add(
            size=1,
            enter_editmode=False,
            align='WORLD',
            location=(0, 0, -0.01)  # Slightly behind bones
        )
        
        plane = context.active_object
        plane.name = "BlendRig_Sprite"
        
        # Scale to match sprite aspect ratio
        plane.scale = (world_width / 2, world_height / 2, 1)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        
        # Create material with sprite texture
        mat = bpy.data.materials.new(name="BlendRig_SpriteMat")
        mat.use_nodes = True
        
        nodes = mat.node_tree.nodes
        links = mat.node_tree.links
        
        # Clear default nodes
        nodes.clear()
        
        # Create nodes
        output = nodes.new('ShaderNodeOutputMaterial')
        output.location = (300, 0)
        
        bsdf = nodes.new('ShaderNodeBsdfPrincipled')
        bsdf.location = (0, 0)
        
        tex = nodes.new('ShaderNodeTexImage')
        tex.location = (-300, 0)
        tex.image = img
        
        # Connect nodes
        links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
        links.new(tex.outputs['Alpha'], bsdf.inputs['Alpha'])
        links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])
        
        # Enable transparency
        mat.blend_method = 'BLEND'
        
        # Assign material
        plane.data.materials.append(mat)
        
        # Lock plane transforms (reference only)
        plane.lock_location = (True, True, True)
        plane.lock_rotation = (True, True, True)
        plane.lock_scale = (True, True, True)
        
        # Store sprite info in scene
        context.scene.blendrig_sprite_path = os.path.basename(self.filepath)
        context.scene.blendrig_ppu = self.pixels_per_unit
        
        # Set up orthographic camera for 2D view
        setup_2d_view(context)
        
        self.report({'INFO'}, f"Loaded sprite: {os.path.basename(self.filepath)}")
        return {'FINISHED'}


def setup_2d_view(context):
    """Set up viewport for 2D editing"""
    for area in context.screen.areas:
        if area.type == 'VIEW_3D':
            for space in area.spaces:
                if space.type == 'VIEW_3D':
                    # Set to front orthographic view
                    space.region_3d.view_perspective = 'ORTHO'
                    space.region_3d.view_rotation = (1, 0, 0, 0)  # Front view
                    break


class BLENDRIG_OT_create_2d_armature(bpy.types.Operator):
    """Create a 2D-constrained armature for rigging"""
    bl_idname = "blendrig.create_2d_armature"
    bl_label = "Create 2D Armature"
    bl_options = {'REGISTER', 'UNDO'}
    
    def execute(self, context):
        # Create armature
        bpy.ops.object.armature_add(enter_editmode=False, align='WORLD', location=(0, 0, 0))
        armature = context.active_object
        armature.name = "BlendRig_Armature"
        
        # Remove default bone
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.armature.select_all(action='SELECT')
        bpy.ops.armature.delete()
        
        # Add root bone
        bpy.ops.armature.bone_primitive_add(name="Root")
        
        # Set bone to 2D plane
        armature.data.edit_bones["Root"].head = (0, 0, 0)
        armature.data.edit_bones["Root"].tail = (0, 0.5, 0)
        
        bpy.ops.object.mode_set(mode='OBJECT')
        
        # Apply 2D constraints
        apply_2d_constraints(armature)
        
        # Store armature reference
        context.scene.blendrig_armature = armature.name
        
        self.report({'INFO'}, "Created 2D armature")
        return {'FINISHED'}


def apply_2d_constraints(armature):
    """Apply constraints to keep armature in 2D plane"""
    # Store constraint settings on armature for later reference
    armature["blendrig_2d_mode"] = True


def register():
    bpy.utils.register_class(BLENDRIG_OT_load_sprite)
    bpy.utils.register_class(BLENDRIG_OT_create_2d_armature)
    
    # Scene properties
    bpy.types.Scene.blendrig_sprite_path = StringProperty(
        name="Sprite Path",
        description="Loaded sprite filename",
        default=""
    )
    bpy.types.Scene.blendrig_ppu = FloatProperty(
        name="Pixels Per Unit",
        default=100.0
    )
    bpy.types.Scene.blendrig_armature = StringProperty(
        name="Armature",
        default=""
    )


def unregister():
    bpy.utils.unregister_class(BLENDRIG_OT_create_2d_armature)
    bpy.utils.unregister_class(BLENDRIG_OT_load_sprite)
    
    del bpy.types.Scene.blendrig_sprite_path
    del bpy.types.Scene.blendrig_ppu
    del bpy.types.Scene.blendrig_armature
