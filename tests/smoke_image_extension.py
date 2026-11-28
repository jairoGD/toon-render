"""Check Tile and Clip on Image Texture Color and Alpha outputs."""

from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
scene.view_settings.view_transform = 'Standard'
scene.render.resolution_x = scene.render.resolution_y = 65
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.toon_transparent = True
scene.camera.data.type = 'ORTHO'
scene.camera.data.ortho_scale = 4.0
scene.camera.location = (0.0, 0.0, 5.0)
scene.camera.rotation_euler = (0.0, 0.0, 0.0)

cube = bpy.data.objects['Cube']
material = toon_render.toon_nodes.create_material(cube)
material.toon_unlit = True
tree = material.toon_tree
surface = next(node for node in tree.nodes if node.bl_idname == 'ToonSurfaceNode')
image = bpy.data.images.new('Extension Test', width=2, height=2, alpha=True)
image.pixels[:] = (1.0, 0.0, 0.0, 1.0) * 4
image.update()
texture = tree.nodes.new('ToonImageTextureNode')
texture.image = image
mapping = tree.nodes.new('ToonMappingNode')
mapping.mapping_type = 'UV'
tree.links.new(mapping.outputs['Vector'], texture.inputs['Vector'])
tree.links.new(texture.outputs['Color'], surface.inputs['Color'])
tree.links.new(texture.outputs['Alpha'], surface.inputs['Alpha'])
assert texture.extension == 'TILE'


def render_case(label):
    path = Path(__file__).with_name('smoke_image_extension_' + label + '.png')
    scene.render.filepath = str(path)
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    result = bpy.data.images.load(str(path), check_existing=False)
    index = (32 * 65 + 32) * 4
    pixel = tuple(result.pixels[index:index + 4])
    bpy.data.images.remove(result)
    path.unlink()
    print(label, pixel)
    return pixel


def opaque_red(pixel):
    assert pixel[0] > 0.9 and pixel[2] < 0.1 and pixel[3] > 0.9, pixel


opaque_red(render_case('tile_inside'))
mapping.mapping_location = (2.0, 0.0, 0.0)
opaque_red(render_case('tile_outside'))
texture.extension = 'CLIP'
assert render_case('clip_outside')[3] < 0.01
mapping.mapping_location = (0.0, 0.0, 0.0)
opaque_red(render_case('clip_inside'))
mapping.mapping_location = (-2.0, 0.0, 0.0)
assert render_case('clip_negative')[3] < 0.01
mapping.mapping_type = 'TRIPLANAR'
mapping.mapping_location = (3.0, 3.0, 3.0)
assert render_case('clip_triplanar')[3] < 0.01
texture.extension = 'TILE'
opaque_red(render_case('tile_triplanar'))
print('TOON_IMAGE_EXTENSION_SMOKE_OK', bpy.app.version_string)
