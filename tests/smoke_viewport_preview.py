"""Exercise scaled and full-resolution Toon viewport drawing in the UI."""

from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

bpy.context.preferences.view.show_splash = False
toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
scene.toon_viewport_resolution = 50
scene.toon_viewport_shadows = True
scene.toon_viewport_effects = True
bpy.data.objects['Light'].data.toon_shadow_enabled = True
effect = scene.world.toon_effects.add()
effect.effect_type = 'OUTLINE'
area = next(area for area in bpy.context.screen.areas if area.type == 'VIEW_3D')
area.spaces.active.shading.type = 'RENDERED'
for editor in bpy.context.screen.areas:
    if editor.type == 'PROPERTIES':
        editor.spaces.active.context = 'RENDER'
sizes = []
original_draw = toon_render.ToonRenderEngine.view_draw


def monitored_draw(self, context, depsgraph):
    original_draw(self, context, depsgraph)
    buffer = self._viewport_resolution_buffer
    sizes.append(buffer[0] if buffer else None)


toon_render.ToonRenderEngine.view_draw = monitored_draw


def check_scaled():
    assert any(size and size[0] > 0 and size[1] > 0 for size in sizes), sizes
    print('TOON_VIEWPORT_HALF_RESOLUTION_OK', sizes[-1], flush=True)
    bpy.ops.screen.screenshot(
        filepath=str(Path(__file__).with_name('smoke_viewport_preview.png')))
    scene.toon_viewport_shadows = False
    scene.toon_viewport_effects = False
    scene.toon_viewport_resolution = 100
    area.tag_redraw()
    bpy.app.timers.register(check_full, first_interval=1.0)
    return None


def check_full():
    assert sizes and sizes[-1] is None, sizes[-5:]
    assert scene.toon_viewport_shadows is False
    assert scene.toon_viewport_effects is False
    print('TOON_VIEWPORT_FULL_RESOLUTION_OK', flush=True)
    bpy.ops.wm.quit_blender()
    return None


bpy.app.timers.register(check_scaled, first_interval=5.0)
