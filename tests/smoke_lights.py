"""Verify that Sun, Point and Spot change the rendered image."""

from pathlib import Path
import math
import sys
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
scene.render.resolution_x = 96
scene.render.resolution_y = 96
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
cube = bpy.data.objects['Cube']
cube.active_material.diffuse_color = (1.0, 1.0, 1.0, 1.0)
lamp = bpy.data.objects['Light']
lamp.location = (0.0, 0.0, 4.0)
lamp.rotation_euler = (0.0, 0.0, 0.0)


def render_case(name):
    bpy.context.view_layer.update()
    print('PACKED_LIGHTS', name, toon_render._scene_lights(bpy.context.evaluated_depsgraph_get())[0])
    path = Path(__file__).with_name('smoke_' + name + '.png')
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path), check_existing=False)
    pixels = list(image.pixels)
    value = sum(pixels[::4]) + sum(pixels[1::4]) + sum(pixels[2::4])
    bpy.data.images.remove(image)
    print(name, round(value, 3))
    return value


lamp.hide_render = True
ambient = render_case('ambient')
lamp.hide_render = False
for light_type in ('SUN', 'POINT', 'SPOT'):
    lamp.data.type = light_type
    lamp.data.energy = 2.0 if light_type == 'SUN' else 1000.0
    if light_type == 'SPOT':
        lamp.data.spot_size = 1.2
        lamp.data.spot_blend = 0.2
    lit = render_case(light_type.lower())
    assert lit > ambient * 1.03, (light_type, ambient, lit)

lamp.rotation_euler.x = math.pi
spot_away = render_case('spot_away')
assert spot_away < lit * 0.98, (spot_away, lit)

print('TOON_LIGHTS_SMOKE_OK')
