"""Verify named UV layers in UV Map and Mapping nodes."""

from pathlib import Path
import sys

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
cube = bpy.data.objects['Cube']
first = cube.data.uv_layers.active
first.name = 'Red UV'
second = cube.data.uv_layers.new(name='Blue UV')
for layer, u in ((first, 0.25), (second, 0.75)):
    layer.data.foreach_set('uv', (u, 0.5) * len(layer.data))
cube.data.uv_layers.active = first

material = toon_render.toon_nodes.create_material(cube)
material.toon_unlit = True
tree = material.toon_tree
surface = next(node for node in tree.nodes if node.bl_idname == 'ToonSurfaceNode')
image = bpy.data.images.new('UV Test', width=2, height=1, alpha=True)
image.pixels[:] = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0, 1.0, 1.0)
image.use_fake_user = True
image.update()
texture = tree.nodes.new('ToonImageTextureNode')
texture.image = image
tree.links.new(texture.outputs['Color'], surface.inputs['Color'])
uv = tree.nodes.new('ToonUVNode')
mapping = tree.nodes.new('ToonMappingNode')
mapping.mapping_type = 'UV'


def render_case(label):
    path = Path(__file__).with_name('smoke_uv_maps_' + label + '.png')
    scene.render.filepath = str(path)
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    result = bpy.data.images.load(str(path), check_existing=False)
    index = (32 * 64 + 32) * 4
    pixel = tuple(result.pixels[index:index + 4])
    bpy.data.images.remove(result)
    path.unlink()
    print(label, pixel)
    return pixel


def expect_color(pixel, channel):
    assert pixel[channel] > 0.8 and pixel[2 - channel] < 0.2, pixel


tree.links.new(uv.outputs['UV'], texture.inputs['Vector'])
uv.uv_map = 'Red UV'
expect_color(render_case('uv_red'), 0)
uv.uv_map = 'Blue UV'
expect_color(render_case('uv_blue'), 2)
tree.links.new(mapping.outputs['Vector'], texture.inputs['Vector'])
mapping.uv_map = 'Red UV'
expect_color(render_case('mapping_red'), 0)
mapping.uv_map = 'Blue UV'
expect_color(render_case('mapping_blue'), 2)
uv.uv_map = ''
tree.links.new(uv.outputs['UV'], texture.inputs['Vector'])
expect_color(render_case('active_red'), 0)
cube.data.uv_layers.active = second
expect_color(render_case('active_blue'), 2)
image.pixels[:] = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0, 1.0, 0.5)
image.update()
other_texture = tree.nodes.new('ToonImageTextureNode')
other_texture.image = image
other_uv = tree.nodes.new('ToonUVNode')
other_uv.uv_map = 'Blue UV'
uv.uv_map = 'Red UV'
tree.links.new(uv.outputs['UV'], texture.inputs['Vector'])
tree.links.new(other_uv.outputs['UV'], other_texture.inputs['Vector'])
tree.links.new(other_texture.outputs['Alpha'], surface.inputs['Alpha'])
scene.toon_transparent = True
mixed = render_case('both_maps')
expect_color(mixed, 0)
assert 0.45 < mixed[3] < 0.55, mixed
print('TOON_UV_MAPS_SMOKE_OK', bpy.app.version_string)
