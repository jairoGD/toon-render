"""Verify solid and hemisphere World ambient light on opposite normals."""

from pathlib import Path
import math
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
scene.view_settings.view_transform = 'Standard'
scene.render.resolution_x = 128
scene.render.resolution_y = 64
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.camera.data.type = 'ORTHO'
scene.camera.data.ortho_scale = 4.0
scene.camera.location = (0.0, 0.0, 5.0)
scene.camera.rotation_euler = (0.0, 0.0, 0.0)
bpy.data.objects['Cube'].hide_render = True
bpy.data.objects['Light'].hide_render = True

mesh = bpy.data.meshes.new('Opposite Normals')
mesh.from_pydata(
    [(-1.8, -0.8, 0.0), (-0.2, -0.8, 0.0), (-0.2, 0.8, 0.0), (-1.8, 0.8, 0.0),
     (0.2, -0.8, 0.0), (1.8, -0.8, 0.0), (1.8, 0.8, 0.0), (0.2, 0.8, 0.0)],
    (), [(0, 1, 2, 3), (7, 6, 5, 4)])
mesh.update()
obj = bpy.data.objects.new('Ambient Samples', mesh)
scene.collection.objects.link(obj)
bpy.context.view_layer.objects.active = obj
obj.select_set(True)
material = toon_render.toon_nodes.create_material(obj)
material.toon_double_sided = True
surface = next(node for node in material.toon_tree.nodes
               if node.bl_idname == 'ToonSurfaceNode')
surface.inputs['Color'].default_value = (1.0, 1.0, 1.0, 1.0)
world = scene.world
world.toon_background_color = (0.0, 0.0, 0.0)


def render_case(name):
    path = Path(__file__).with_name('smoke_world_ambient_' + name + '.png')
    scene.render.filepath = str(path)
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path), check_existing=False)
    pixels = image.pixels
    left = tuple(pixels[(32 * 128 + 32) * 4:(32 * 128 + 32) * 4 + 4])
    right = tuple(pixels[(32 * 128 + 96) * 4:(32 * 128 + 96) * 4 + 4])
    bpy.data.images.remove(image)
    path.unlink()
    print(name, left, right)
    return left, right


assert world.toon_ambient_mode == 'SOLID'
assert abs(world.toon_ambient_intensity - 0.16) < 1e-5
world.toon_ambient_color = (0.0, 1.0, 0.0)
world.toon_ambient_intensity = 1.0
left, right = render_case('solid')
assert all(pixel[1] > 0.9 and pixel[0] < 0.1 and pixel[2] < 0.1
           for pixel in (left, right))

world.toon_ambient_mode = 'HEMISPHERE'
world.toon_ambient_sky_color = (1.0, 0.0, 0.0)
world.toon_ambient_ground_color = (0.0, 0.0, 1.0)
world.toon_ambient_tilt_x = math.pi / 2
left, right = render_case('hemisphere')
assert left[0] > 0.9 and left[2] < 0.1, left
assert right[2] > 0.9 and right[0] < 0.1, right

world.toon_ambient_tilt_x = -math.pi / 2
left, right = render_case('tilted')
assert left[2] > 0.9 and right[0] > 0.9

world.toon_ambient_intensity = 0.0
left, right = render_case('zero_intensity')
assert all(max(pixel[:3]) < 0.1 for pixel in (left, right))

material.toon_unlit = True
left, right = render_case('unlit')
assert all(min(pixel[:3]) > 0.9 for pixel in (left, right))
print('TOON_WORLD_AMBIENT_SMOKE_OK', bpy.app.version_string)
