"""Check Sun cascade splits, atlas sizes, and compact shader transforms."""

from pathlib import Path
import math
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render
from toon_render import shadows

toon_render.register()
scene = bpy.context.scene
camera = scene.camera
light_data = bpy.data.lights.new('Cascade Test Sun', 'SUN')
light = bpy.data.objects.new('Cascade Test Sun', light_data)
scene.collection.objects.link(light)
light.rotation_euler = (0.45, -0.6, 0.1)
light_data.toon_shadow_distance = 80.0
light_data.toon_shadow_cascades = '3'
camera_view = camera.matrix_world.inverted()
projection = shadows._perspective(
    camera.data.angle, camera.data.clip_start, camera.data.clip_end)
cascades, splits, meta, transforms, atlas_width = shadows._cascade_setup(
    light_data, light.matrix_world, camera_view, projection, 1024)

assert [item[1] for item in cascades] == [1024, 1024, 512]
assert [item[2] for item in cascades] == [0, 1024, 2048]
assert atlas_width == 2560
assert meta[0] == 80.0 and meta[2] == 3.0
assert 0.0 < splits[0] < splits[1] < splits[2] <= 80.0
assert abs(splits[0] - 5.0) < 0.001
assert abs(splits[1] - 20.0) < 0.001
light_data.toon_shadow_distance = 100.0
wide_cascades, wide_splits, wide_meta, _, _ = shadows._cascade_setup(
    light_data, light.matrix_world, camera_view, projection, 1024)
assert abs(wide_splits[0] - splits[0]) < 0.001
assert abs(wide_splits[1] - splits[1]) < 0.001
assert abs(wide_cascades[0][0][0][0] - cascades[0][0][0][0]) < 0.0001
light_data.toon_shadow_distance = 5.0
short_cascades, short_splits, short_meta, _, _ = shadows._cascade_setup(
    light_data, light.matrix_world, camera_view, projection, 1024)
short_texel = 2.0 / abs(short_cascades[0][0][0][0]) / 1024
wide_texel = 2.0 / abs(wide_cascades[0][0][0][0]) / 1024
assert wide_texel < short_texel * 2.0, (short_texel, wide_texel)
assert wide_meta[0] >= short_meta[0] * 19.9
light_data.toon_shadow_distance = 80.0
world_texels = [2.0 / abs(matrix[0][0]) / resolution
                for matrix, resolution, _ in cascades]
assert world_texels[0] < world_texels[1] < world_texels[2], world_texels

for index in (0, 1):
    depth = (camera.data.clip_start + splits[index]) * 0.5
    position = camera.matrix_world @ Vector((0.0, 0.0, -depth))
    point = Vector((*position, 1.0))
    far_clip = cascades[2][0] @ point
    actual_clip = cascades[index][0] @ point
    transform, shift = transforms[index]
    reconstructed = (
        far_clip.x * transform[0] + transform[3],
        far_clip.y * transform[1] + shift[0],
        far_clip.z * transform[2] + shift[1],
    )
    assert max(abs(reconstructed[axis] - actual_clip[axis])
               for axis in range(3)) < 0.0001

print('TOON_CASCADES_SMOKE_OK', bpy.app.version_string, world_texels,
      'near 5/100', short_texel, wide_texel)

light_data.toon_shadow_cascades = '5'
light_data.toon_shadow_cascade_middle_range = 50.0
light_data.toon_shadow_distance = 100.0
five_cascades, five_splits, five_meta, five_transforms, five_width = shadows._cascade_setup(
    light_data, light.matrix_world, camera_view, projection, 1024)
assert [item[1] for item in five_cascades] == [1024, 1024, 1024, 512, 512]
assert [item[2] for item in five_cascades] == [0, 1024, 2048, 3072, 3584]
assert five_width == 4096
assert abs(five_splits[0] - (camera.data.clip_start +
                             (5.0 - camera.data.clip_start) * 0.3)) < 0.001
assert abs(five_splits[1] - 5.0) < 0.001
assert abs(five_splits[2] - math.sqrt(250.0)) < 0.001
assert abs(five_splits[3] - 50.0) < 0.001
assert abs(five_meta[0] - 100.0) < 0.01 and five_meta[2] == 5.0
assert len(five_transforms) == 4
for index, (transform, shift) in enumerate(five_transforms):
    lower = camera.data.clip_start if index == 0 else five_splits[index - 1]
    depth = (lower + five_splits[index]) * 0.5
    position = camera.matrix_world @ Vector((0.0, 0.0, -depth))
    point = Vector((*position, 1.0))
    far_clip = five_cascades[-1][0] @ point
    actual_clip = five_cascades[index][0] @ point
    reconstructed = (
        far_clip.x * transform[0] + transform[3],
        far_clip.y * transform[1] + shift[0],
        far_clip.z * transform[2] + shift[1],
    )
    assert max(abs(reconstructed[axis] - actual_clip[axis])
               for axis in range(3)) < 0.0001
print('TOON_FIVE_CASCADES_SMOKE_OK', bpy.app.version_string, five_splits)
light_data.toon_shadow_cascades = '3'
light_data.toon_shadow_cascade_middle_range = 20.0

# Exercise the far tile in the renderer, not only the projection math.
scene.render.engine = 'TOON_RENDER'
scene.render.resolution_x = 256
scene.render.resolution_y = 256
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
bpy.data.objects['Light'].hide_render = True
bpy.data.objects['Cube'].hide_render = True
camera.location = (0.0, -25.0, 10.0)
camera.rotation_euler = (Vector((0.0, 8.0, 0.0)) - camera.location).to_track_quat('-Z', 'Y').to_euler()
camera.data.lens = 35.0
bpy.ops.mesh.primitive_plane_add(size=80.0)
ground = bpy.context.object
ground_mat = toon_render.toon_nodes.create_material(ground)
ground_mat.toon_cast_shadow = False
bpy.ops.mesh.primitive_cube_add(size=2.0, location=(0.0, 12.0, 1.0))
caster = bpy.context.object
toon_render.toon_nodes.create_material(caster)
light_data.energy = 2.0
light_data.toon_shadow_distance = 45.0
light_data.toon_shadow_resolution = '512'
light_data.toon_shadow_enabled = True
light.rotation_euler = (math.radians(30), math.radians(-35), 0.0)
bpy.context.view_layer.update()
far_setup = shadows._cascade_setup(
    light_data, light.matrix_world, camera.matrix_world.inverted(),
    shadows._perspective(camera.data.angle, camera.data.clip_start,
                         camera.data.clip_end), 512)
far_depth = -(camera.matrix_world.inverted() @ caster.location).z
assert far_setup[1][1] < far_depth < far_setup[1][2], (
    far_depth, far_setup[1])


def render_sum(name):
    path = Path(__file__).with_name('smoke_cascade_' + name + '.png')
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path), check_existing=False)
    pixels = tuple(image.pixels)
    value = sum(pixels[::4]) + sum(pixels[1::4]) + sum(pixels[2::4])
    bpy.data.images.remove(image)
    return value


light_data.toon_shadow_enabled = False
without_shadow = render_sum('far_without')
light_data.toon_shadow_enabled = True
with_shadow = render_sum('far_with')
assert without_shadow - with_shadow > 10.0, (
    without_shadow, with_shadow, far_depth)
print('TOON_CASCADE_FAR_SHADOW_OK', bpy.app.version_string,
      round(without_shadow - with_shadow, 2), round(far_depth, 2))
light_data.toon_shadow_cascades = '5'
light_data.toon_shadow_cascade_middle_range = 50.0
light_data.toon_shadow_distance = 100.0
five_shadow = render_sum('five_with')
assert without_shadow - five_shadow > 10.0, (
    without_shadow, five_shadow, far_depth)
print('TOON_FIVE_CASCADES_RENDER_OK', bpy.app.version_string,
      round(without_shadow - five_shadow, 2))
light_data.toon_shadow_resolution = '2048'
five_shadow_full = render_sum('five_2048_with')
assert without_shadow - five_shadow_full > 10.0, (
    without_shadow, five_shadow_full)
print('TOON_FIVE_CASCADES_2048_OK', bpy.app.version_string,
      round(without_shadow - five_shadow_full, 2))
