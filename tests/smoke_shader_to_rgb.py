"""Verify Shader to RGB, direct output color, and independent output alpha."""

from pathlib import Path
import sys
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
scene.render.resolution_x = 96
scene.render.resolution_y = 96
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
cube = bpy.data.objects['Cube']
material = toon_render.toon_nodes.create_material(cube)
tree = material.toon_tree
surface = next(node for node in tree.nodes if node.bl_idname == 'ToonSurfaceNode')
output = next(node for node in tree.nodes if node.bl_idname == 'ToonMaterialOutputNode')
surface.inputs['Color'].default_value = (0.8, 0.6, 0.3, 1.0)
bpy.data.objects['Light'].hide_render = True
sun_data = bpy.data.lights.new('Shader Test Sun', 'SUN')
sun = bpy.data.objects.new('Shader Test Sun', sun_data)
scene.collection.objects.link(sun)
sun.data.energy = 2.0


def render(name):
    path = Path(__file__).with_name('smoke_shader_to_rgb_' + name + '.png')
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path), check_existing=False)
    pixels = list(image.pixels)
    bpy.data.images.remove(image)
    center = (48 * 96 + 48) * 4
    return tuple(pixels[center:center + 4]), round(sum(pixels[::4]), 2)


direct_lit, _ = render('surface')
output.inputs['Alpha'].default_value = 0.0
surface_output_clear, _ = render('surface_output_alpha_zero')
assert abs(surface_output_clear[0] - direct_lit[0]) > 0.05
output.inputs['Alpha'].default_value = 1.0
converter = tree.nodes.new('ToonShaderToRGBNode')
tree.links.new(surface.outputs['Shader'], converter.inputs['Shader'])
tree.links.new(converter.outputs['Color'], output.inputs['Color'])
converted, _ = render('converted')
assert max(abs(a - b) for a, b in zip(direct_lit, converted)) < 0.01, (
    direct_lit, converted)
sun.data.toon_shadow_enabled = True
converted_shadow, _ = render('converted_shadow')
assert converted_shadow[0] > 0.0
sun.data.toon_shadow_enabled = False

ramp = tree.nodes.new('ToonColorRampNode')
ramp.ramp_texture.color_ramp.interpolation = 'CONSTANT'
ramp.ramp_texture.color_ramp.elements[0].color = (0.05, 0.05, 0.4, 1.0)
ramp.ramp_texture.color_ramp.elements[1].color = (0.9, 0.2, 0.05, 1.0)
tree.links.new(converter.outputs['Color'], ramp.inputs['Fac'])
tree.links.new(ramp.outputs['Color'], output.inputs['Color'])
toon_color, toon_sum = render('toon_ramp')
assert max(abs(a - b) for a, b in zip(converted[:3], toon_color[:3])) > 0.1, (
    converted, toon_color)
sun.hide_render = True
_, dark_toon_sum = render('toon_ramp_no_sun')
assert abs(toon_sum - dark_toon_sum) > 10, (toon_sum, dark_toon_sum)
sun.hide_render = False

rgb = tree.nodes.new('ToonRGBNode')
rgb.outputs['Color'].default_value = (0.8, 0.2, 0.1, 1.0)
tree.links.new(rgb.outputs['Color'], output.inputs['Color'])
direct_color_sun, _ = render('direct_color_sun')
sun.hide_render = True
direct_color_dark, _ = render('direct_color_no_sun')
assert max(abs(a - b) for a, b in zip(direct_color_sun, direct_color_dark)) < 0.01
tree.links.remove(output.inputs['Surface'].links[0])
direct_color_only, _ = render('direct_color_without_surface')
assert max(abs(a - b) for a, b in zip(direct_color_sun, direct_color_only)) < 0.01

output.inputs['Alpha'].default_value = 0.25
quarter, _ = render('output_alpha_quarter')
output.inputs['Alpha'].default_value = 0.0
clear, _ = render('output_alpha_zero')
output.inputs['Alpha'].default_value = 1.0
opaque, _ = render('output_alpha_one')
assert opaque[0] > clear[0] + 0.1, (clear, opaque)
assert clear[0] < quarter[0] < opaque[0], (clear, quarter, opaque)
surface.inputs['Alpha'].default_value = 0.5
tree.links.new(surface.outputs['Alpha'], output.inputs['Alpha'])
half, _ = render('surface_alpha_output')
assert clear[0] < half[0] < opaque[0], (clear, half, opaque)

print('SHADER_TO_RGB', direct_lit, converted, toon_color,
      direct_color_sun, direct_color_dark, clear, half, opaque)
blend_path = str(Path(__file__).with_name('smoke_shader_to_rgb.blend'))
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
bpy.ops.wm.open_mainfile(filepath=blend_path)
reloaded_tree = bpy.data.objects['Cube'].active_material.toon_tree
reloaded_output = next(node for node in reloaded_tree.nodes
                       if node.bl_idname == 'ToonMaterialOutputNode')
assert reloaded_output.inputs['Color'].is_linked
assert reloaded_output.inputs['Alpha'].is_linked
assert any(node.bl_idname == 'ToonShaderToRGBNode' for node in reloaded_tree.nodes)
print('TOON_SHADER_TO_RGB_SMOKE_OK')
