"""Reproduce Blender's restricted add-on registration environment."""

from pathlib import Path
import sys
import bpy
from bpy_restrict_state import RestrictBlend

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

with RestrictBlend():
    toon_render.register()

assert bpy.app.timers.is_registered(toon_render._deferred_initial_sync)
scene = bpy.context.scene
scene.view_settings.view_transform = 'AgX'
scene.render.engine = 'TOON_RENDER'
assert toon_render._deferred_initial_sync() is None
assert scene.view_settings.view_transform == 'Standard'
toon_render.unregister()
print('TOON_RESTRICTED_INSTALL_SMOKE_OK')
