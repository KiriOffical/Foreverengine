"""
Kiri Personality Plugin - Renderer Module
Lightweight 2D rendering using native tkinter (no external UI frameworks)
"""

from .window import AvatarWindow
from .canvas import AnimationCanvas
from .compositor import Compositor

__all__ = [
    'AvatarWindow',
    'AnimationCanvas',
    'Compositor'
]
