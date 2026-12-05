"""
Blender 3D Procedural Video Generator for musicvid
Uses Blender's Python API (bpy) headlessly to render procedural 3D clips.
"""

from .runner import (
    is_blender_available,
    render_blender_clip,
    _clean_temp_frames,
    _execute_blender_process,
)
from .registry import build_scene_script

__all__ = [
    "is_blender_available",
    "render_blender_clip",
    "build_scene_script",
    "_clean_temp_frames",
    "_execute_blender_process",
]
