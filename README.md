# BlendRig: 2D Animation Pipeline for Unity & Blender

**BlendRig** bridges the gap between Unity's built-in 2D animation tools (`SpriteSkin`) and Blender's powerful 3D animation capabilities. It allows you to rig in Unity, animate in Blender, and import back to Unity seamlessly.

## 🌟 Key Features
- **Unity Rig Sync**: Exports your `SpriteSkin` bone hierarchy to Blender with 1:1 precision.
- **Visual Context**: Automatically displays your sprite in Blender so you can animate with visual references.
- **Non-Destructive**: Does not modify your Unity hierarchy; only drives animation data.
- **Smart Validation**: Self-correcting export prevents broken hierarchies and coordinate mismatch.

## 📦 Installation

### Unity
1. Copy the `BlendRig` folder to `Assets/Editor`.
2. Ensure you have the **2D Animation** package installed via Package Manager.

### Blender
1. Open Blender > Edit > Preferences > Add-ons.
2. Click **Install...** and select the `BlendRig` folder (or zip).
3. Enable **Import-Export: BlendRig: 2D Animation Pipeline**.

## 🚀 Workflow

### 1. Unity: Export Skeleton
1. Select your character (with `SpriteSkin`).
2. Go to **BlendRig > Open Exporter**.
3. Click **Export Skeleton**.
   - This creates a `.json` file representing your rig.

### 2. Blender: Import & Animate
1. Open the **BlendRig** tab (N-panel).
2. Click **Import Skeleton2D**.
3. Select the exported JSON.
   - Your character appears as a textured plane with bones attached.
4. Animate in **Pose Mode**.

### 3. Blender: Export Animation
1. Create an Action (e.g., "Run").
2. Set the output name in the BlendRig panel.
3. Click **Export Animation JSON**.

### 4. Unity: Import Animation
1. Go to **BlendRig > Open Importer**.
2. Drag exported animation JSON.
3. Click **Create AnimationClip**.
   - A `.anim` file is created, ready for your Animator Controller.

## 🛠 Troubleshooting
- **Sprite not showing?** Check if the sprite path in Unity has special characters.
- **Bones exploded?** Ensure you didn't apply transforms in Blender Object Mode. Animate only in Pose Mode.
