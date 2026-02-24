"""
BlendRig: Unity 2D Animation Authoring Bridge
Blender add-on for authoring 2D sprite rigs and animations
"""

bl_info = {
    "name": "BlendRig: 2D Animation Pipeline",
    "author": "BlendRig Team",
    "version": (2, 2, 0),
    "blender": (4, 5, 0),
    "location": "View3D > Sidebar > BlendRig",
    "description": "Bidirectional 2D skeletal animation pipeline for Unity",
    "category": "Import-Export",
}

from . import operator
from . import new_operators
from . import panel
from . import sprite_loader
from . import bone_constraints
from . import validator


def register():
    validator.register()
    operator.register()
    new_operators.register()
    panel.register()
    sprite_loader.register()
    bone_constraints.register()


def unregister():
    bone_constraints.unregister()
    sprite_loader.unregister()
    panel.unregister()
    new_operators.unregister()
    operator.unregister()
    validator.unregister()


if __name__ == "__main__":
    register()
