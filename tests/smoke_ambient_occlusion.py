"""Render a contact AO scene and exercise presets and color sources."""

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
plane_surface.inputs['Color'].default_value = (1.0, 1.0, 1.0, 1.0)


def render_case(name):
    path = Path(__file__).with_name('smoke_ao_' + name + '.png')
    scene.render.filepath = str(path)
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path), check_existing=False)
    pixels = tuple(image.pixels)
    bpy.data.images.remove(image)
    print('AO_CASE', name, sum(pixels[::4]), sum(pixels[1::4]), sum(pixels[2::4]))
    return pixels


plain = render_case('plain')
assert bpy.ops.toon_render.add_post_effect(effect_type='AO') == {'FINISHED'}
effect = scene.world.toon_effects[0]
assert effect.name == 'Ambient Occlusion'
assert effect.ao_cavity_type == 'WORLD'
assert (effect.ao_samples, effect.ao_resolution) == (32, 75)
assert abs(effect.ao_radius - 0.6) < 0.0001
assert abs(effect.ao_strength - 0.6) < 0.0001
assert abs(effect.ao_bias - 0.25) < 0.0001
assert abs(effect.bl_rna.properties['ao_bias'].hard_max - 0.6) < 0.0001
effect.ao_quality = 'PERFORMANCE'
assert (effect.ao_samples, effect.ao_resolution) == (24, 50)
effect.ao_quality = 'QUALITY'
assert (effect.ao_samples, effect.ao_resolution) == (64, 100)
effect.ao_radius = 1.0
effect.ao_strength = 3.0
effect.ao_quality = 'BALANCE'
assert (effect.ao_samples, effect.ao_resolution) == (32, 75)
balanced = render_case('balanced')
assert sum(balanced[::4]) < sum(plain[::4]) - 10.0
effect.ao_quality = 'QUALITY'
black = render_case('black')
assert sum(black[::4]) < sum(plain[::4]) - 10.0
assert max(abs(a - b) for a, b in zip(black[3::4], plain[3::4])) < 0.01

effect.ao_color = (0.0, 0.0, 1.0)
blue = render_case('blue')
assert sum(blue[2::4]) > sum(black[2::4]) + 5.0

effect.ao_quality = 'PERFORMANCE'
performance = render_case('performance')
assert sum(performance[::4]) < sum(plain[::4]) - 5.0

effect.ao_quality = 'QUALITY'
effect.ao_color = (0.0, 0.0, 0.0)
effect.limit_to_materials = True
item = effect.materials.add()
item.material = cube_material
filtered = render_case('filtered')
assert sum(filtered[::4]) > sum(black[::4]) + 40.0
effect.limit_to_materials = False

assert bpy.ops.toon_render.add_post_effect(effect_type='MOSAIC') == {'FINISHED'}
world = scene.world
world.toon_effects[1].pixel_size = 7
cascade = render_case('cascade')
assert sum(abs(a - b) for a, b in zip(cascade, black)) > 10.0
assert bpy.ops.toon_render.remove_post_effect() == {'FINISHED'}

effect.enabled = False
disabled = render_case('disabled')
assert max(abs(a - b) for a, b in zip(disabled, plain)) < 0.01

camera.data.type = 'PERSP'
camera.data.lens = 38.0
perspective_plain = render_case('perspective_plain')
effect.enabled = True
perspective_ao = render_case('perspective_ao')
assert sum(perspective_ao[::4]) < sum(perspective_plain[::4]) - 5.0

# Screen curvature must react to a smooth convex surface; World and Both
# must remain separate selectable modes.
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16,
                                     radius=0.5, location=(1.0, 0.0, 0.5))
sphere = bpy.context.object
for polygon in sphere.data.polygons:
    polygon.use_smooth = True
sphere_material = toon_render.toon_nodes.create_material(sphere)
sphere_material.toon_unlit = True
effect.ao_cavity_type = 'SCREEN'
screen = render_case('screen')
effect.ao_strength = 0.0
screen_no_strength = render_case('screen_no_strength')
effect.ao_strength = 3.0
effect.ao_screen_ridge = 0.0
effect.ao_screen_valley = 0.0
screen_off = render_case('screen_off')
assert sum(abs(a - b) for a, b in zip(screen, screen_off)) > 1.0
assert max(abs(a - b) for a, b in zip(screen_no_strength, screen_off)) < 0.01
effect.ao_screen_ridge = 1.0
effect.ao_screen_valley = 1.0
effect.ao_cavity_type = 'BOTH'
both = render_case('both')
assert sum(abs(a - b) for a, b in zip(both, screen)) > 1.0
print('TOON_AO_SMOKE_OK', bpy.app.version_string)
