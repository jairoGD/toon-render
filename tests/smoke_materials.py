"""Run with Blender --background --factory-startup --python smoke_materials.py."""

from pathlib import Path
import sys
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
scene.render.resolution_x = 256
scene.render.resolution_y = 256
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = str(Path(__file__).with_name('smoke_materials.png'))

original = bpy.data.objects['Cube']
original.location.x = -1.0
original.scale = (0.65, 0.65, 0.65)
second = original.copy()
second.data = original.data.copy()
second.location.x = 1.0
scene.collection.objects.link(second)

for obj, name, rgba in (
    (original, 'Red texture', (1.0, 0.05, 0.05, 1.0)),
    (second, 'Green texture', (0.05, 1.0, 0.05, 1.0)),
):
    image = bpy.data.images.new(name, width=4, height=4)
    image.pixels[:] = rgba * 16
    image.update()
    material = toon_render.toon_nodes.create_material(obj)
    material.name = name
    tree = material.toon_tree
    surface = next(node for node in tree.nodes if node.bl_idname == 'ToonSurfaceNode')
    texture = tree.nodes.new('ToonImageTextureNode')
    texture.location = (-500, 0)
    texture.image = image
    tree.links.new(texture.outputs['Color'], surface.inputs['Color'])

bpy.ops.render.render(write_still=True)
print('TOON_MATERIAL_SMOKE_OK')
