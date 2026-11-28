"""Exercise direct and explicit normal maps with real Toon Render output."""

from pathlib import Path
import math
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render
from toon_render import toon_graph

toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
scene.view_settings.view_transform = 'Standard'
scene.render.resolution_x = 64
scene.render.resolution_y = 64
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.world.toon_ambient_intensity = 0.05
bpy.data.objects['Cube'].hide_render = True
bpy.data.objects['Light'].hide_render = True

camera = scene.camera
camera.location = (0.0, 0.0, 4.0)
camera.rotation_euler = (0.0, 0.0, 0.0)
camera.data.type = 'ORTHO'
camera.data.ortho_scale = 2.5

bpy.ops.mesh.primitive_plane_add(size=2.0)
plane = bpy.context.object
plane.data.uv_layers.new(name='Second UV')
plane.data.uv_layers.active = plane.data.uv_layers['UVMap']
material = toon_render.toon_nodes.create_material(plane)
surface = next(node for node in material.toon_tree.nodes
               if node.bl_idname == 'ToonSurfaceNode')
surface.inputs['Color'].default_value = (0.7, 0.7, 0.7, 1.0)
surface.inputs['Roughness'].default_value = 1.0
assert 'Normal' in surface.inputs

sun_data = bpy.data.lights.new('Normal Test Sun', 'SUN')
sun = bpy.data.objects.new('Normal Test Sun', sun_data)
scene.collection.objects.link(sun)
sun.rotation_euler = (0.0, math.radians(45), 0.0)
sun_data.energy = 0.6


def make_image(name, color):
    image = bpy.data.images.new(name, width=1, height=1, alpha=True,
                                float_buffer=True)
    image.colorspace_settings.name = 'Non-Color'
    image.pixels[:] = (*color, 1.0)
    image.update()
    return image


neutral = make_image('Neutral normal', (0.5, 0.5, 1.0))
tilted = make_image('Tilted normal', (0.853553, 0.5, 0.853553))
green_tilted = make_image('Green tilted normal', (0.5, 0.853553, 0.853553))
texture = material.toon_tree.nodes.new('ToonImageTextureNode')
texture.image = tilted


def brightness(name):
    path = Path(__file__).with_name('smoke_normal_' + name + '.png')
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path), check_existing=False)
    offset = (32 * 64 + 32) * 4
    value = sum(image.pixels[offset:offset + 3]) / 3.0
    bpy.data.images.remove(image)
    return value


baseline = brightness('baseline')
material.toon_tree.links.new(texture.outputs['Color'], surface.inputs['Normal'])
direct = brightness('direct')
texture.image = neutral
neutral_result = brightness('neutral')
texture.image = tilted

normal_map = material.toon_tree.nodes.new('ToonNormalMapNode')
material.toon_tree.links.new(texture.outputs['Color'], normal_map.inputs['Color'])
material.toon_tree.links.new(normal_map.outputs['Normal'], surface.inputs['Normal'])
normal_map.inputs['Strength'].default_value = 0.0
zero_strength = brightness('zero_strength')
normal_map.inputs['Strength'].default_value = 1.0
full_strength = brightness('full_strength')

assert direct > baseline + 0.04, (baseline, direct)
assert abs(neutral_result - baseline) < 0.02, (baseline, neutral_result)
assert abs(zero_strength - baseline) < 0.02, (baseline, zero_strength)
assert abs(full_strength - direct) < 0.02, (direct, full_strength)

output = next(node for node in material.toon_tree.nodes
              if node.bl_idname == 'ToonMaterialOutputNode')
shader_to_rgb = material.toon_tree.nodes.new('ToonShaderToRGBNode')
material.toon_tree.links.new(surface.outputs['Shader'], shader_to_rgb.inputs['Shader'])
material.toon_tree.links.new(shader_to_rgb.outputs['Color'], output.inputs['Color'])
converted = brightness('shader_to_rgb')
assert abs(converted - full_strength) < 0.02, (converted, full_strength)
material.toon_tree.links.remove(output.inputs['Color'].links[0])

normal_map.uv_map = 'Second UV'
graph = toon_graph.compile_material(material, next(
    node for node in material.toon_tree.nodes
    if node.bl_idname == 'ToonMaterialOutputNode'), surface)
assert toon_graph.uv_map_attribute_id('Second UV') in graph.vertex_attributes
named_uv_result = brightness('named_uv')
assert math.isfinite(named_uv_result) and named_uv_result > 0.1
normal_map.uv_map = ''
for space in ('OBJECT', 'WORLD', 'BLENDER_OBJECT', 'BLENDER_WORLD'):
    normal_map.space = space
    result = brightness(space.lower())
    assert math.isfinite(result), (space, result)
normal_map.space = 'TANGENT'
texture.image = green_tilted
sun.rotation_euler = (math.radians(-45), 0.0, 0.0)
normal_map.convention = 'OPENGL'
opengl = brightness('opengl')
normal_map.convention = 'DIRECTX'
directx = brightness('directx')
assert opengl > directx + 0.1, (opengl, directx)
assert not normal_map.invert_y
normal_map.convention = 'OPENGL'
normal_map.invert_y = True
inverted_y = brightness('invert_y')
assert abs(inverted_y - directx) < 0.02, (inverted_y, directx)
normal_map.convention = 'DIRECTX'
double_flip = brightness('double_flip')
assert abs(double_flip - opengl) < 0.02, (double_flip, opengl)
sun_data.toon_shadow_enabled = True
sun_data.toon_shadow_resolution = '256'
shadow_result = brightness('with_shadows')
assert shadow_result > 0.1 and math.isfinite(shadow_result), shadow_result

old_surface = material.toon_tree.nodes.new('ToonSurfaceNode')
old_surface.inputs.remove(old_surface.inputs['Normal'])
toon_render.toon_nodes.ensure_surface_pbr_inputs()
assert 'Normal' in old_surface.inputs

print('TOON_NORMAL_MAP_SMOKE_OK', bpy.app.version_string,
      round(baseline, 3), round(direct, 3), round(neutral_result, 3),
      round(zero_strength, 3), round(full_strength, 3))
