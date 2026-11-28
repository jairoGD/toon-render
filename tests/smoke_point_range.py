"""Verify Point range, fade and falloff in the rendered scene."""

from pathlib import Path
import sys
import tempfile

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
scene.view_settings.view_transform = 'Standard'
scene.render.resolution_x = scene.render.resolution_y = 64
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.world.toon_ambient_intensity = 0.0
cube = bpy.data.objects['Cube']
toon_render.toon_nodes.create_material(cube)
light = bpy.data.objects['Light']
light.location = (0.0, 0.0, 4.0)
light.data.type = 'POINT'
light.data.energy = 100.0


def render_sum(folder, label):
    path = Path(folder) / (label + '.png')
    scene.render.filepath = str(path)
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path), check_existing=False)
    pixels = list(image.pixels)
    bpy.data.images.remove(image)
    return sum(pixels[::4]) + sum(pixels[1::4]) + sum(pixels[2::4])


with tempfile.TemporaryDirectory() as folder:
    light.data.toon_shadow_distance = 2.0
    light.data.toon_point_range_fade = 0.0
    light.data.toon_point_falloff = 'INVERSE_SQUARE'
    outside = render_sum(folder, 'outside')
    light.data.toon_shadow_distance = 20.0
    inside = render_sum(folder, 'inside')
    assert inside > outside + 15.0, (outside, inside)
    light.data.toon_shadow_distance = 5.0
    hard = render_sum(folder, 'hard')
    light.data.toon_point_range_fade = 1.0
    soft = render_sum(folder, 'soft')
    assert hard > soft + 10.0, (hard, soft)
    light.data.toon_point_falloff = 'LINEAR'
    linear = render_sum(folder, 'linear')
    light.data.toon_point_falloff = 'CONSTANT'
    constant = render_sum(folder, 'constant')
    assert constant > linear + 1.0, (linear, constant)
    light.data.toon_shadow_enabled = True
    shadowed = render_sum(folder, 'shadowed')
    assert shadowed >= 0.0

print('TOON_POINT_RANGE_OK', bpy.app.version_string,
      outside, inside, hard, soft, linear, constant, shadowed, flush=True)
