"""Exercise Vertex Color, Object Color and every Mapping mode in Blender 4.5."""

from pathlib import Path
import sys
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
scene.view_settings.view_transform = 'Standard'
scene.render.resolution_x = 48
scene.render.resolution_y = 48
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
cube = bpy.data.objects['Cube']
material = toon_render.toon_nodes.create_material(cube)
material.toon_unlit = True
tree = material.toon_tree
surface = next(node for node in tree.nodes if node.bl_idname == 'ToonSurfaceNode')


def render_case(name):
    path = Path(__file__).with_name('smoke_mapping_' + name + '.png')
    scene.render.filepath = str(path)
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path), check_existing=False)
    center = tuple(image.pixels[(24 * 48 + 24) * 4:(24 * 48 + 24) * 4 + 4])
    bpy.data.images.remove(image)
    path.unlink()
    print(name, center)
    return center


corner = cube.data.color_attributes.new(name='Corner Red', type='FLOAT_COLOR', domain='CORNER')
corner.data.foreach_set('color', (1.0, 0.0, 0.0, 1.0) * len(corner.data))
point = cube.data.color_attributes.new(name='Point Blue', type='FLOAT_COLOR', domain='POINT')
point.data.foreach_set('color', (0.0, 0.0, 1.0, 1.0) * len(point.data))
vertex = tree.nodes.new('ToonVertexColorNode')
vertex.attribute_name = 'Corner Red'
tree.links.new(vertex.outputs['Color'], surface.inputs['Color'])
red = render_case('corner')
assert red[0] > 0.8 and red[2] < 0.1, red
vertex.attribute_name = 'Point Blue'
blue = render_case('point')
assert blue[2] > 0.8 and blue[0] < 0.1, blue

object_color = tree.nodes.new('ToonObjectColorNode')
cube.color = (0.0, 1.0, 0.0, 1.0)
tree.links.new(object_color.outputs['Color'], surface.inputs['Color'])
green = render_case('object')
assert green[1] > 0.8 and green[0] < 0.1, green

image = bpy.data.images.new('Mapping Colors', width=2, height=2, alpha=True)
image.pixels[:] = (0.2, 0.7, 0.3, 1.0) * 4
image.update()
texture = tree.nodes.new('ToonImageTextureNode')
texture.image = image
tree.nodes.active = texture
texture.inputs.remove(texture.inputs['Vector'])
toon_render.toon_nodes.ensure_image_vector_inputs()
assert 'Vector' in texture.inputs
mapping = tree.nodes.new('ToonMappingNode')
mapping.location = (-360.0, 120.0)
assert tuple(mapping.location) == (-360.0, 120.0)
assert tuple(mapping.mapping_location) == (0.0, 0.0, 0.0)
tree.links.new(mapping.outputs['Vector'], texture.inputs['Vector'])
tree.links.new(texture.outputs['Color'], surface.inputs['Color'])
for mode in ('UV', 'OBJECT', 'WORLD', 'TRIPLANAR', 'MATCAP'):
    mapping.mapping_type = mode
    color = render_case(mode.lower())
    assert color[1] > color[0] > 0.1 and color[3] > 0.9, (mode, color)

scene.toon_transparent = True
image.pixels[:] = (0.2, 0.7, 0.3, 0.5) * 4
image.update()
tree.links.new(texture.outputs['Alpha'], surface.inputs['Alpha'])
sun = bpy.data.objects['Light']
sun.data.type = 'SUN'
sun.data.toon_shadow_enabled = True
sun.data.toon_shadow_resolution = '256'
for mode in ('TRIPLANAR', 'MATCAP'):
    mapping.mapping_type = mode
    color = render_case(mode.lower() + '_alpha_shadow')
    assert 0.4 < color[3] < 0.6, (mode, color)

print('TOON_MAPPING_NODES_SMOKE_OK')
