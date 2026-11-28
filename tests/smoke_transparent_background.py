"""Verify World background color and PNG alpha for regular and additive materials."""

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
scene.world.toon_background_color = (0.2, 0.4, 0.6)
cube = bpy.data.objects['Cube']


def render_case(name):
    path = Path(__file__).with_name('smoke_transparent_' + name + '.png')
    scene.render.filepath = str(path)
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path), check_existing=False)
    pixels = image.pixels
    center = tuple(pixels[(24 * 48 + 24) * 4:(24 * 48 + 24) * 4 + 4])
    corner = tuple(pixels[:4])
    bpy.data.images.remove(image)
    path.unlink()
    print(name, center, corner)
    return center, corner


cube.hide_render = True
colored, _ = render_case('colored')
assert colored[3] > 0.99 and colored[1] > colored[0], colored

scene.toon_transparent = True
assert scene.render.image_settings.color_mode == 'RGBA'
empty, _ = render_case('empty')
assert empty[3] < 0.01, empty

cube.hide_render = False
material = toon_render.toon_nodes.create_material(cube)
material.toon_unlit = True
surface = next(node for node in material.toon_tree.nodes
               if node.bl_idname == 'ToonSurfaceNode')
surface.inputs['Color'].default_value = (1.0, 0.0, 0.0, 1.0)
surface.inputs['Alpha'].default_value = 0.5
regular, corner = render_case('regular')
assert 0.4 < regular[3] < 0.6, regular
assert corner[3] < 0.01, corner

output = next(node for node in material.toon_tree.nodes
              if node.bl_idname == 'ToonMaterialOutputNode')
additive = material.toon_tree.nodes.new('ToonAdditiveNode')
additive.inputs['Color'].default_value = (1.0, 0.0, 0.0, 0.5)
material.toon_tree.links.new(additive.outputs['Shader'], output.inputs['Surface'])
additive_result, corner = render_case('additive')
assert 0.4 < additive_result[3] < 0.6, additive_result
assert additive_result[0] > 0.4, additive_result
assert corner[3] < 0.01, corner

effect = scene.world.toon_effects.add()
effect.effect_type = 'MOSAIC'
_, corner = render_case('mosaic')
assert corner[3] < 0.01, corner
effect.effect_type = 'OUTLINE'
_, corner = render_case('outline')
assert corner[3] < 0.01, corner

mesh_panels = toon_render.properties_data_mesh
for panel in (mesh_panels.DATA_PT_vertex_groups, mesh_panels.DATA_PT_shape_keys,
              mesh_panels.DATA_PT_vertex_colors, mesh_panels.DATA_PT_mesh_attributes):
    assert 'TOON_RENDER' in panel.COMPAT_ENGINES, panel.__name__
assert toon_render.properties_world.WORLD_PT_viewport_display.draw is toon_render._draw_world_viewport_display
print('TOON_TRANSPARENT_BACKGROUND_SMOKE_OK')
