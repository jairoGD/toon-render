"""Verify the Toon light panel exposes values used by the renderer."""

from pathlib import Path
import sys
from types import SimpleNamespace
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
light_object = bpy.data.objects['Light']
light = light_object.data
light.type = 'SUN'
light.color = (0.2, 0.4, 0.8)
light.energy = 2.5
bpy.context.view_layer.update()

count, positions, colors, directions, inner = toon_render._scene_lights(
    bpy.context.evaluated_depsgraph_get())
assert count == 1 and positions[0][3] == 0.0, (count, positions[0])
assert all(abs(a - b) < 1e-5 for a, b in zip(colors[0], (0.2, 0.4, 0.8, 2.5))), colors[0]
assert not toon_render.shadows.TOON_PT_light_settings.poll(
    SimpleNamespace(scene=scene, light=None))

bpy.ops.object.select_all(action='DESELECT')
light_object.select_set(True)
bpy.context.view_layer.objects.active = light_object
assert toon_render.shadows.TOON_PT_light_settings.poll(
    SimpleNamespace(scene=scene, light=light))
for light_type in ('POINT', 'SPOT'):
    light.type = light_type
    bpy.context.view_layer.update()
    assert toon_render.shadows.TOON_PT_light_settings.poll(
        SimpleNamespace(scene=scene, light=light))
    _, positions, colors, _, _ = toon_render._scene_lights(
        bpy.context.evaluated_depsgraph_get())
    assert positions[0][3] == (1.0 if light_type == 'POINT' else 2.0)
    assert abs(colors[0][3] - 2.5) < 1e-5
print('TOON_LIGHT_CONTROLS_SMOKE_OK')
