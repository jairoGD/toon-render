"""Render two materials on one mesh through batches sharing one VBO."""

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
scene.render.filepath = str(Path(__file__).with_name('smoke_shared_vbo.png'))

camera = scene.camera
local_vertices = (
    (-1.0, -0.6, -5.0), (0.0, -0.6, -5.0),
    (0.0, 0.6, -5.0), (-1.0, 0.6, -5.0),
    (0.0, -0.6, -5.0), (1.0, -0.6, -5.0),
    (1.0, 0.6, -5.0), (0.0, 0.6, -5.0),
)
vertices = [camera.matrix_world @ Vector(co) for co in local_vertices]
mesh = bpy.data.meshes.new('Two Material Quads')
mesh.from_pydata(vertices, (), ((0, 1, 2, 3), (4, 5, 6, 7)))
mesh.update()
obj = bpy.data.objects.new('Two Material Quads', mesh)
scene.collection.objects.link(obj)
for name in ('Red Placeholder', 'Green Placeholder'):
    mesh.materials.append(bpy.data.materials.new(name))
for slot, color in enumerate(((1.0, 0.0, 0.0, 1.0),
                              (0.0, 1.0, 0.0, 1.0))):
    obj.active_material_index = slot
    material = toon_render.toon_nodes.create_material(obj)
    material.toon_unlit = True
    surface = next(node for node in material.toon_tree.nodes
                   if node.bl_idname == 'ToonSurfaceNode')
    surface.inputs['Color'].default_value = color
    if slot == 1:
        image = bpy.data.images.new('Green Texture', width=2, height=2)
        image.pixels[:] = color * 4
        image.update()
        texture = material.toon_tree.nodes.new('ToonImageTextureNode')
        texture.image = image
        material.toon_tree.links.new(texture.outputs['Color'], surface.inputs['Color'])
mesh.polygons[0].material_index = 0
mesh.polygons[1].material_index = 1
bpy.context.view_layer.update()

bpy.ops.render.render(write_still=True)
image = bpy.data.images.load(scene.render.filepath, check_existing=False)
pixels = image.pixels
red_dominant = 0
green_dominant = 0
for offset in range(0, len(pixels), 4):
    red, green, blue = pixels[offset:offset + 3]
    if red > green + 0.15 and red > blue + 0.15:
        red_dominant += 1
    if green > red + 0.15 and green > blue + 0.15:
        green_dominant += 1
print('MATERIAL_PIXELS', red_dominant, green_dominant)
assert red_dominant > 100 and green_dominant > 100
print('TOON_SHARED_VBO_SMOKE_OK')
