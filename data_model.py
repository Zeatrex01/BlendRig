"""
BlendRig Data Model (V2 - Unity 2D Animation)
Data structures for 2D skeletal animation export
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class RigBone2D:
    """Single bone for Unity 2D Animation system"""
    name: str
    parent_id: int  # Index of parent bone (-1 for root)
    position: tuple[float, float]  # Local position (x, y)
    rotation: float  # Z rotation in radians
    length: float  # Bone length
    
    def to_dict(self) -> dict:
        """Convert to JSON-serializable dict matching Unity format"""
        return {
            "name": self.name,
            "parentId": self.parent_id,
            "position": {"x": self.position[0], "y": self.position[1]},
            "rotation": self.rotation,
            "length": self.length
        }


@dataclass
class PositionKeyframe:
    """Position keyframe for animation"""
    time: float
    value: tuple[float, float]  # x, y
    
    def to_dict(self) -> dict:
        return {
            "time": self.time,
            "value": {"x": self.value[0], "y": self.value[1]}
        }


@dataclass
class RotationKeyframe:
    """Rotation keyframe for animation (Z axis only)"""
    time: float
    value: float  # Z rotation in radians
    
    def to_dict(self) -> dict:
        return {
            "time": self.time,
            "value": self.value
        }


@dataclass
class ScaleKeyframe:
    """Scale keyframe for animation"""
    time: float
    value: tuple[float, float]  # x, y scale
    
    def to_dict(self) -> dict:
        return {
            "time": self.time,
            "value": {"x": self.value[0], "y": self.value[1]}
        }


@dataclass
class AnimationTrack:
    """Animation track for a single bone"""
    bone: str
    position_keys: list[PositionKeyframe] = field(default_factory=list)
    rotation_keys: list[RotationKeyframe] = field(default_factory=list)
    scale_keys: list[ScaleKeyframe] = field(default_factory=list)
    
    def to_dict(self) -> dict:
        result = {"bone": self.bone}
        
        if self.position_keys:
            result["positionKeys"] = [k.to_dict() for k in self.position_keys]
        if self.rotation_keys:
            result["rotationKeys"] = [k.to_dict() for k in self.rotation_keys]
        if self.scale_keys:
            result["scaleKeys"] = [k.to_dict() for k in self.scale_keys]
            
        return result


@dataclass
class AnimationClip:
    """Single animation clip"""
    name: str
    fps: float
    duration: float
    tracks: list[AnimationTrack]
    
    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "fps": self.fps,
            "duration": self.duration,
            "tracks": [track.to_dict() for track in self.tracks]
        }


# Keep old classes for backward compatibility
@dataclass
class RigBone:
    """Single bone in skeleton hierarchy (legacy 3D format)"""
    name: str
    parent: Optional[str]
    position: tuple[float, float, float]
    rotation: tuple[float, float, float]
    scale: tuple[float, float, float]
    
    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "parent": self.parent,
            "position": list(self.position),
            "rotation": list(self.rotation),
            "scale": list(self.scale)
        }


@dataclass
class RigSkeleton:
    """Complete skeleton hierarchy (legacy)"""
    bones: list[RigBone]
    
    def to_dict(self) -> dict:
        return {
            "bones": [bone.to_dict() for bone in self.bones]
        }


@dataclass
class RigMesh:
    """Mesh geometry and vertex weights (legacy)"""
    name: str
    vertices: list[tuple[float, float, float]]
    triangles: list[tuple[int, int, int]]
    uvs: list[tuple[float, float]]
    weights: list[dict[str, float]]
    
    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "vertices": self.vertices,
            "triangles": self.triangles,
            "uvs": self.uvs,
            "weights": self.weights
        }
