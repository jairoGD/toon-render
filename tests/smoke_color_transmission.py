"""Verify Color Transmission works independently of Ambient Occlusion."""

from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
scene.render.resolution_x = 128
scene.render.resolution_y = 128
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.view_settings.view_transform = 'Standard'
scene.world.toon_background_color = (1.0, 1.0, 1.0)
scene.world.toon_ambient_intensity = 1.0
bpy.data.objects['Light'].hide_render = True

camera = scene.camera
camera.data.type = 'ORTHO'
camera.data.ortho_scale = 4.5
camera.location = (2.6, -3.8, 3.5)
camera.rotation_euler = (Vector((0.0, 0.0, 0.2)) - camera.location).to_track_quat('-Z', 'Y').to_euler()

cube = bpy.data.objects['Cube']
cube.location = (0.0, 0.0, 0.48)
cube.scale = (0.5, 0.5, 0.5)
cube_material = toon_render.toon_nodes.create_material(cube)
cube_material.toon_unlit = True
cube_surface = next(node for node in cube_material.toon_tree.nodes
                    if node.bl_idname == 'ToonSurfaceNode')
cube_surface.inputs['Color'].default_value = (1.0, 0.0, 0.0, 1.0)

bpy.ops.mesh.primitive_plane_add(size=3.5)
plane = bpy.context.object
plane_material = toon_render.toon_nodes.create_material(plane)
plane_material.toon_unlit = True
plane_surface = next(node for node in plane_material.toon_tree.nodes
                     if node.bl_idname == 'ToonSurfaceNode')
plane_surface.inputs['Color'].default_value = (0.0, 0.0, 1.0, 1.0)


def render_case(name):
    path = Path(__file__).with_name('smoke_transmission_' + name + '.png')
    scene.render.filepath = str(path)
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path), check_existing=False)
    pixels = tuple(image.pixels)
    bpy.data.images.remove(image)
    return pixels


plain_blue = render_case('plain_blue')
assert bpy.ops.toon_render.add_post_effect(effect_type='TRANSMISSION') == {'FINISHED'}
world = scene.world
effect = world.toon_effects[0]
assert effect.name == 'Color Transmission' and effect.effect_type == 'TRANSMISSION'
assert effect.transmission_blend_mode == 'OVERLAY'
assert len(world.toon_effects) == 1
effect.ao_quality = 'QUALITY'
effect.ao_radius = 1.0
effect.ao_strength = 3.0
effect.transmission_strength = 0.8
effect.transmission_blend_mode = 'MIX'
blue_pixels = [index for index in range(128 * 128)
               if plain_blue[4 * index] < 0.05
               and plain_blue[4 * index + 2] > 0.8]
assert len(blue_pixels) > 100

red_to_blue = render_case('red_to_blue')
bright_red = sum(red_to_blue[4 * index] for index in blue_pixels)
mixed = [index for index in blue_pixels
         if red_to_blue[4 * index] > 0.05
         and red_to_blue[4 * index + 2] > 0.05]
assert len(mixed) > 5, len(mixed)

# The donor material controls only the color it transmits to nearby faces.
assert cube_material.toon_transmission_strength == 1.0
assert plane_material.toon_transmission_strength == 1.0
cube_material.toon_transmission_strength = 0.0
no_donor = render_case('donor_zero')
assert max(abs(no_donor[4 * index + channel]
               - plain_blue[4 * index + channel])
           for index in blue_pixels for channel in range(3)) < 0.01
cube_material.toon_transmission_strength = 3.0
strong_donor = render_case('donor_strong')
strong_red = sum(strong_donor[4 * index] for index in blue_pixels)
assert strong_red > bright_red * 1.2, (strong_red, bright_red)
cube_material.toon_transmission_strength = 1.0
effect.limit_to_materials = True
effect.materials.add().material = plane_material
filtered_receiver = render_case('filtered_receiver')
assert max(abs(filtered_receiver[4 * index + channel]
               - red_to_blue[4 * index + channel])
           for index in blue_pixels for channel in range(3)) < 0.01
effect.limit_to_materials = False
effect.materials.clear()

# Midtone faces reveal the different formulas without channel clipping.
plane_surface.inputs['Color'].default_value = (0.25, 0.35, 0.55, 1.0)
cube_surface.inputs['Color'].default_value = (0.75, 0.5, 0.2, 1.0)
mode_images = {}
for mode in ('MIX', 'ADD', 'SCREEN', 'OVERLAY'):
    effect.transmission_blend_mode = mode
    mode_images[mode] = render_case('mode_' + mode.lower())
for left, right in (('MIX', 'ADD'), ('ADD', 'SCREEN'),
                    ('SCREEN', 'OVERLAY'), ('OVERLAY', 'MIX')):
    difference = sum(abs(a - b) for a, b in zip(mode_images[left], mode_images[right]))
    assert difference > 1.0, (left, right, difference)
effect.transmission_blend_mode = 'MIX'
plane_surface.inputs['Color'].default_value = (0.0, 0.0, 1.0, 1.0)
cube_surface.inputs['Color'].default_value = (1.0, 0.0, 0.0, 1.0)

effect.transmission_strength = 0.0
zero_strength = render_case('zero_strength')
assert max(abs(a - b) for a, b in zip(zero_strength, plain_blue)) < 0.01
effect.transmission_strength = 0.8

cube_surface.inputs['Color'].default_value = (0.1, 0.0, 0.0, 1.0)
dark_to_blue = render_case('dark_to_blue')
dark_red = sum(dark_to_blue[4 * index] for index in blue_pixels)
assert dark_red < bright_red * 0.2, (dark_red, bright_red)

cube_surface.inputs['Color'].default_value = (0.0, 0.0, 0.0, 1.0)
black_to_blue = render_case('black_to_blue')
effect.enabled = False
black_without_transfer = render_case('black_without_transfer')
effect.enabled = True
for mode in ('MIX', 'ADD', 'SCREEN', 'OVERLAY'):
    effect.transmission_blend_mode = mode
    black_mode = (black_to_blue if mode == 'MIX' else
                  render_case('black_' + mode.lower()))
    assert max(abs(black_mode[4 * index + channel]
                   - black_without_transfer[4 * index + channel])
               for index in blue_pixels for channel in range(3)) < 0.01, mode
effect.transmission_blend_mode = 'MIX'

plane_surface.inputs['Color'].default_value = (1.0, 0.0, 0.0, 1.0)
cube_surface.inputs['Color'].default_value = (0.0, 0.0, 1.0, 1.0)
effect.enabled = False
plain_red = render_case('plain_red')
red_pixels = [index for index in range(128 * 128)
              if plain_red[4 * index] > 0.8
              and plain_red[4 * index + 2] < 0.05]
effect.enabled = True
effect.transmission_strength = 0.8
blue_to_red = render_case('blue_to_red')
assert any(blue_to_red[4 * index + 2] > 0.05
           and blue_to_red[4 * index] > 0.05 for index in red_pixels)

# The effects remain separate and can be stacked in either order.
assert bpy.ops.toon_render.add_post_effect(effect_type='AO') == {'FINISHED'}
ao = world.toon_effects[1]
assert tuple(ao.ao_color) == (0.0, 0.0, 0.0)
ao.ao_radius = 1.0
ao.ao_strength = 3.0
stacked = render_case('stacked')
assert sum(abs(a - b) for a, b in zip(stacked, blue_to_red)) > 1.0
ao.enabled = False
assert max(abs(a - b) for a, b in zip(render_case('ao_disabled'), blue_to_red)) < 0.01
assert bpy.ops.toon_render.remove_post_effect() == {'FINISHED'}
assert len(world.toon_effects) == 1 and world.toon_effects[0].effect_type == 'TRANSMISSION'
assert bpy.ops.toon_render.remove_post_effect() == {'FINISHED'}
assert max(abs(a - b) for a, b in zip(render_case('removed'), plain_red)) < 0.01
print('TOON_COLOR_TRANSMISSION_SMOKE_OK', bpy.app.version_string)
