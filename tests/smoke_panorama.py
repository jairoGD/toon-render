"""Render the same equirectangular camera on Blender 4.5 and 5.3."""

from pathlib import Path
import importlib
import os
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

# Simulate installing a newer ZIP while Blender still holds the old submodule.
del toon_render.panorama.COMPOSITE_FRAGMENT_SHADER
toon_render = importlib.reload(toon_render)
assert toon_render.panorama.COMPOSITE_FRAGMENT_SHADER

toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
scene.toon_panorama_compositing = os.environ.get('TOON_PANORAMA_COMPOSITING', 'GPU')
scene.view_settings.view_transform = 'Standard'
scene.render.resolution_x = 128
scene.render.resolution_y = 64
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.toon_transparent = True
scene.camera.location = (0, 0, 0)
scene.camera.rotation_euler = (0, 0, 0)
scene.camera.data.type = 'PANO'
scene.camera.data.panorama_type = 'EQUIRECTANGULAR'
scene.camera.data.toon_panorama_quality = 1.25
bpy.data.objects['Cube'].hide_render = True

for name, location, color in (
    ('Front', (0, 0, -3), (1, 0, 0, 1)),
    ('Right', (3, 0, 0), (0, 1, 0, 1)),
    ('Back', (0, 0, 3), (0, 0, 1, 1)),
    ('Left', (-3, 0, 0), (1, 1, 0, 1)),
):
    bpy.ops.mesh.primitive_cube_add(size=1.5, location=location)
    obj = bpy.context.object
    obj.name = name
    material = toon_render.toon_nodes.create_material(obj)
    material.toon_unlit = True
    surface = next(node for node in material.toon_tree.nodes
                   if node.bl_idname == 'ToonSurfaceNode')
    surface.inputs['Color'].default_value = color


def render_case(label):
    path = Path(__file__).with_name('smoke_panorama_' + label + '.png')
    scene.render.filepath = str(path)
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path), check_existing=False)
    pixels = list(image.pixels)
    bpy.data.images.remove(image)
    path.unlink()
    return lambda x, y: tuple(pixels[(y * 128 + x) * 4:(y * 128 + x) * 4 + 4])


sample = render_case('full')
front = sample(64, 32)
right = sample(96, 32)
back = sample(0, 32)
left = sample(32, 32)
pole = sample(64, 63)
print('FULL', front, right, back, left, pole)
assert front[0] > 0.7 and front[3] > 0.9, front
assert right[1] > 0.7 and right[3] > 0.9, right
assert back[2] > 0.7 and back[3] > 0.9, back
assert left[0] > 0.7 and left[1] > 0.7 and left[3] > 0.9, left
assert pole[3] < 0.01, pole

scene.camera.data.longitude_min = -1.0
scene.camera.data.longitude_max = 1.0
sample = render_case('crop')
print('CROP', sample(64, 32), sample(0, 32))
assert sample(64, 32)[0] > 0.7
assert sample(0, 32)[2] < 0.2
scene.camera.data.longitude_min = 3.0
scene.camera.data.longitude_max = 3.1
sample = render_case('back_only')
assert sample(64, 32)[2] > 0.7, sample(64, 32)
scene.camera.data.longitude_min = -3.14159265
scene.camera.data.longitude_max = 3.14159265
effect = scene.world.toon_effects.add()
effect.effect_type = 'MOSAIC'
sample = render_case('mosaic')
assert sample(64, 32)[3] > 0.9
scene.world.toon_effects.clear()
scene.camera.data.panorama_type = 'FISHEYE_EQUISOLID'
scene.camera.data.fisheye_lens = 10.5
scene.camera.data.fisheye_fov = 3.14159265
sample = render_case('equisolid')
print('EQUISOLID', sample(64, 32), sample(125, 32), sample(0, 0))
assert sample(64, 32)[0] > 0.7 and sample(64, 32)[3] > 0.9
assert sample(125, 32)[3] < 0.01
assert sample(0, 0)[3] < 0.01
assert 'TOON_RENDER' in toon_render.properties_data_camera.DATA_PT_context_camera.COMPAT_ENGINES
print('TOON_PANORAMA_SMOKE_OK', bpy.app.version_string)
