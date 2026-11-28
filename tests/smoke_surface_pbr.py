"""Check Toon Surface roughness, metalness, and unlit rendering."""

from pathlib import Path
import sys
import os

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
scene.view_settings.view_transform = 'Standard'
scene.render.resolution_x = 96
scene.render.resolution_y = 96
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.world.toon_background_color = (0.0, 0.0, 0.0)
scene.world.toon_ambient_intensity = 0.0

bpy.data.objects['Cube'].hide_render = True
camera = scene.camera
camera.location = (0.0, -5.0, 1.0)
camera.rotation_euler = (Vector((0.0, 0.0, 0.0)) - camera.location).to_track_quat('-Z', 'Y').to_euler()

lamp = bpy.data.objects['Light']
lamp.data.type = 'SUN'
lamp.data.energy = 2.0
lamp.rotation_euler = (Vector((0.0, 0.0, 0.0)) - Vector((0.0, -5.0, 1.0))).to_track_quat('-Z', 'Y').to_euler()

bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16)
obj = bpy.context.object
for polygon in obj.data.polygons:
    polygon.use_smooth = True
material = toon_render.toon_nodes.create_material(obj)
surface = next(node for node in material.toon_tree.nodes if node.bl_idname == 'ToonSurfaceNode')
surface.inputs['Color'].default_value = (0.9, 0.12, 0.04, 1.0)
assert surface.inputs['Roughness'].default_value == 0.5
assert surface.inputs['Metalness'].default_value == 0.0


def render_case(roughness, metalness, unlit=False, label=''):
    surface.inputs['Roughness'].default_value = roughness
    surface.inputs['Metalness'].default_value = metalness
    material.toon_unlit = unlit
    case_name = label or f'{roughness:g}_{metalness:g}_{int(unlit)}'
    path = Path(__file__).with_name('smoke_surface_pbr_' + case_name + '.png')
    scene.render.filepath = str(path)
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path), check_existing=False)
    pixels = list(image.pixels)
    bpy.data.images.remove(image)
    if not os.getenv('TOON_KEEP_PBR'):
        path.unlink()
    center = tuple(pixels[(48 * 96 + 48) * 4:(48 * 96 + 48) * 4 + 3])
    sum_green = sum(pixels[1::4])
    print('PBR_CASE', roughness, metalness, unlit, center, sum_green)
    return center, sum_green


glossy, glossy_green = render_case(0.0, 0.0, label='glossy')
rough, rough_green = render_case(1.0, 0.0, label='rough')
assert glossy[1] > rough[1] + 0.25, (glossy, rough)
assert abs(glossy_green - rough_green) > 1.0, (glossy_green, rough_green)

metal, metal_green = render_case(0.0, 1.0)
assert metal_green < glossy_green * 0.5, (metal_green, glossy_green)

unlit_rough, _ = render_case(1.0, 0.0, True)
unlit_metal, _ = render_case(0.0, 1.0, True)
assert all(abs(a - b) < 0.01 for a, b in zip(unlit_rough, unlit_metal))

# Roughness must never darken the underlying white diffuse color.
lamp.hide_render = True
scene.world.toon_ambient_intensity = 0.4
surface.inputs['Color'].default_value = (1.0, 1.0, 1.0, 1.0)
ambient_smooth, _ = render_case(0.0, 0.0, label='ambient_smooth')
ambient_rough, _ = render_case(1.0, 0.0, label='ambient_rough')
assert all(abs(a - b) < 0.01 for a, b in zip(ambient_smooth, ambient_rough)), (
    ambient_smooth, ambient_rough)
surface.inputs['Color'].default_value = (0.9, 0.12, 0.04, 1.0)
scene.world.toon_ambient_intensity = 0.0
lamp.hide_render = False

material.toon_unlit = False
value = material.toon_tree.nodes.new('ToonValueNode')
value.outputs['Value'].default_value = 1.0
material.toon_tree.links.new(value.outputs['Value'], surface.inputs['Roughness'])
rgb = material.toon_tree.nodes.new('ToonRGBNode')
rgb.outputs['Color'].default_value = (1.0, 1.0, 1.0, 1.0)
material.toon_tree.links.new(rgb.outputs['Color'], surface.inputs['Metalness'])
linked, linked_green = render_case(0.0, 0.0, label='linked')
assert linked[0] < metal[0] and linked_green < rough_green * 0.5, (linked, metal, rough)
print('TOON_SURFACE_PBR_SMOKE_OK', bpy.app.version_string)
