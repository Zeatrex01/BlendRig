# BlendRig - Unity 2D Animation Authoring Bridge

Blender add-on for authoring 2D sprite rigs and animations for Unity's native 2D Animation system.

## Features

### Sprite Reference Loading
- Load PNG sprite as visual reference
- Automatic scale based on Unity Pixels Per Unit (PPU)
- Orthographic 2D view setup

### 2D Bone Authoring
- Create 2D-constrained armatures
- Bones locked to XY plane
- Z rotation only
- Automatic 2D constraint enforcement

### Animation Authoring
- Standard Blender timeline workflow
- Keyframe position (XY) and rotation (Z)
- Multiple animation clips via Actions
- NLA track support

### Unity-Compatible Export
- Clean JSON format matching Unity 2D Animation
- SpriteBone hierarchy
- Animation clips with per-bone tracks
- Validation guards for unsupported transforms

## Installation

1. Download this folder
2. Blender → Edit → Preferences → Add-ons → Install
3. Select the folder or `__init__.py`
4. Enable "BlendRig: 2D Rig Exporter"

## Workflow

### 1. Load Sprite
- Open BlendRig panel (N key → BlendRig tab)
- Click "Load Sprite"
- Select your PNG character
- Set PPU (default 100, same as Unity)

### 2. Create Armature
- Click "Create 2D Armature"
- Use "Add Bone" to create skeleton
- Parent bones for hierarchy

### 3. Animate
- Use Blender's standard animation tools
- Create Actions for different clips (walk, run, idle)
- Only XY position and Z rotation are exported

### 4. Validate
- Click "Validate Rig"
- Fix any errors before export

### 5. Export
- Click "Export 2D Rig"
- Set sprite name and FPS
- Save JSON file

### 6. Unity Import
- In Unity: BlendRig → 2D Animation Importer
- Select sprite and JSON
- Click Import

## JSON Format

```json
{
  "sprite": "character.png",
  "bones": [
    {
      "name": "Root",
      "parentId": -1,
      "position": {"x": 0, "y": 0},
      "rotation": 0,
      "length": 1.0
    }
  ],
  "animations": [
    {
      "name": "walk",
      "fps": 30,
      "duration": 1.0,
      "tracks": [
        {
          "bone": "Root",
          "positionKeys": [{"time": 0, "value": {"x": 0, "y": 0}}],
          "rotationKeys": [{"time": 0, "value": 0}]
        }
      ]
    }
  ]
}
```

## Limitations (By Design)

- **2D Only**: No Z position, only Z rotation
- **No Mesh Export**: Bones and animation only
- **No FBX/GLTF**: JSON data format only
- **No IK/Constraints**: Bake animations before export
- **Unity Authoring**: Unity side is read-only

## Requirements

- Blender 4.0+
- Unity 2D Animation package

## File Structure

```
BlendRig/
├── __init__.py          # Add-on entry point
├── data_model.py        # Data structures
├── exporter.py          # JSON export
├── operator.py          # Export operator
├── panel.py             # UI panels
├── sprite_loader.py     # PNG loading
├── bone_constraints.py  # 2D enforcement
├── validator.py         # Validation checks
└── README.md
```

## License

MIT
