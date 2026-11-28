"""Check Standard is selected when a scene enters Toon Render."""

from pathlib import Path
import sys
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

toon_render.register()
scene = bpy.context.scene
scene.view_settings.view_transform = 'AgX'
scene.render.engine = 'TOON_RENDER'
# Blender only dispatches message-bus notifications in its UI event loop.
toon_render._sync_color_management()
assert scene.view_settings.view_transform == 'Standard'

# Editing Color Management while Toon is active remains possible.
scene.view_settings.view_transform = 'AgX'
toon_render._sync_color_management()
assert scene.view_settings.view_transform == 'AgX'

scene.render.engine = 'BLENDER_EEVEE_NEXT'
toon_render._sync_color_management()
scene.render.engine = 'TOON_RENDER'
toon_render._sync_color_management()
assert scene.view_settings.view_transform == 'Standard'

scene.view_settings.view_transform = 'AgX'
toon_render._toon_load_post('')
assert scene.view_settings.view_transform == 'Standard'

toon_render.unregister()
print('TOON_COLOR_MANAGEMENT_SMOKE_OK')
