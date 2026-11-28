"""A strong Point/Spot light must be able to make white material white."""

from pathlib import Path
import sys
import tempfile

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
scene.render.resolution_x = scene.render.resolution_y = 64
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.view_settings.view_transform = 'Standard'
scene.world.toon_ambient_intensity = 0.0
bpy.data.objects['Cube'].hide_render = True
camera = scene.camera
bpy.ops.mesh.primitive_plane_add(size=3.0)
plane = bpy.context.object
plane.location = camera.matrix_world @ Vector((0.0, 0.0, -5.0))
plane.rotation_euler = camera.rotation_euler
material = toon_render.toon_nodes.create_material(plane)
surface = next(node for node in material.toon_tree.nodes
               if node.bl_idname == 'ToonSurfaceNode')
surface.inputs['Color'].default_value = (1.0, 1.0, 1.0, 1.0)
light = bpy.data.objects['Light']
light.location = camera.matrix_world @ Vector((0.0, 0.0, -3.0))
light.rotation_euler = camera.rotation_euler
light.data.toon_shadow_distance = 10.0
light.data.toon_point_range_fade = 0.0


def render_center(folder, name):
    path = Path(folder) / (name + '.png')
    scene.render.filepath = str(path)
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path), check_existing=False)
    pixel = tuple(image.pixels[(32 * 64 + 32) * 4:(32 * 64 + 32) * 4 + 4])
    bpy.data.images.remove(image)
    return pixel


with tempfile.TemporaryDirectory() as folder:
    results = {}
    for light_type in ('POINT', 'SPOT'):
        light.data.type = light_type
        light.data.energy = 10.0
        dim = render_center(folder, light_type + '_dim')
        light.data.energy = 10000.0
        bright = render_center(folder, light_type + '_bright')
        assert max(dim[:3]) < 0.8, (light_type, dim)
        assert min(bright[:3]) > 0.99, (light_type, bright)
        results[light_type] = (dim, bright)

print('TOON_LIGHT_POWER_OK', bpy.app.version_string, results, flush=True)
