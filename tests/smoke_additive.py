"""Check conventional additive blending and color-management defaults."""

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
scene.render.image_settings.file_format = 'OPEN_EXR'
scene.view_settings.view_transform = 'Standard'
bpy.data.objects['Light'].hide_render = True

red_object = bpy.data.objects['Cube']
blue_object = red_object.copy()
blue_object.data = red_object.data.copy()
scene.collection.objects.link(blue_object)


def additive_material(obj, name, color):
    material = toon_render.toon_nodes.create_material(obj)
    material.name = name
    tree = material.toon_tree
    surface = next(n for n in tree.nodes if n.bl_idname == 'ToonSurfaceNode')
    output = next(n for n in tree.nodes if n.bl_idname == 'ToonMaterialOutputNode')
    additive = tree.nodes.new('ToonAdditiveNode')
    additive.inputs['Color'].default_value = color
    tree.links.new(additive.outputs['Shader'], output.inputs['Surface'])
    tree.nodes.remove(surface)
    assert toon_render._material_surface(material)[1] == 'ADDITIVE'
    return material, output, additive


red_material, red_output, red_node = additive_material(
    red_object, 'Red additive', (0.3, 0.0, 0.0, 1.0))
blue_material, blue_output, blue_node = additive_material(
    blue_object, 'Blue additive', (0.0, 0.0, 0.3, 1.0))


def render_case(name):
    path = Path(__file__).with_name('smoke_additive_' + name + '.exr')
    scene.render.filepath = str(path)
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path), check_existing=False)
    pixels = image.pixels
    center = (48 * 96 + 48) * 4
    result = tuple(pixels[center:center + 4])
    bpy.data.images.remove(image)
    return result


red_object.hide_render = True
blue_object.hide_render = True
background = render_case('background')
red_object.hide_render = False
red = render_case('red')
red_object.hide_render = True
blue_object.hide_render = False
blue = render_case('blue')
red_object.hide_render = False
both = render_case('both')
assert abs(red[0] - (background[0] + 0.3)) < 0.01, (background, red)
assert abs(blue[2] - (background[2] + 0.3)) < 0.01, (background, blue)
assert abs(both[0] - (background[0] + 0.3)) < 0.01, both
assert abs(both[2] - (background[2] + 0.3)) < 0.01, both
assert all(abs(value[3] - 1.0) < 0.001 for value in (background, red, blue, both))

rgb = blue_material.toon_tree.nodes.new('ToonRGBNode')
rgb.outputs['Color'].default_value = (0.0, 0.0, 0.3, 1.0)
blue_material.toon_tree.links.new(rgb.outputs['Color'], blue_node.inputs['Color'])
linked_color = render_case('linked_color')
assert all(abs(a - b) < 0.02 for a, b in zip(both, linked_color)), (
    both, linked_color)

red_node.inputs['Color'].default_value = (0.3, 0.0, 0.0, 0.0)
red_invisible = render_case('red_invisible')
assert all(abs(a - b) < 0.01 for a, b in zip(red_invisible, blue)), (
    red_invisible, blue)
red_node.inputs['Color'].default_value = (0.3, 0.0, 0.0, 1.0)

sun_data = bpy.data.lights.new('Additive Sun', 'SUN')
sun = bpy.data.objects.new('Additive Sun', sun_data)
scene.collection.objects.link(sun)
sun.data.energy = 3.0
sunlit = render_case('sunlit')
assert all(abs(a - b) < 0.02 for a, b in zip(both, sunlit)), (both, sunlit)

red_node.intensity = 2.0
double_intensity = render_case('double_intensity')
assert abs(double_intensity[0] - (both[0] + 0.3)) < 0.01, (
    both, double_intensity)
red_node.intensity = 1.0

white_object = red_object.copy()
white_object.data = red_object.data.copy()
scene.collection.objects.link(white_object)
white_material = toon_render.toon_nodes.create_material(white_object)
white_material.toon_unlit = True
white_surface = next(n for n in white_material.toon_tree.nodes
                     if n.bl_idname == 'ToonSurfaceNode')
white_surface.inputs['Color'].default_value = (1.0, 1.0, 1.0, 1.0)
red_object.hide_render = True
blue_object.hide_render = True
white_background = render_case('white_background')
red_object.hide_render = False
blue_object.hide_render = False
on_white = render_case('on_white')
assert all(value > 0.95 for value in white_background[:3]), white_background
assert on_white[0] > 1.25 and on_white[2] > 1.25, (
    white_background, on_white)
assert on_white[3] == 1.0, on_white
white_object.hide_render = True

red_node.inputs['Color'].default_value = (1.0, 1.0, 1.0, 1.0)
red_node.intensity = 4.0
blue_object.hide_render = True
hdr = render_case('hdr')
assert abs(hdr[0] - 4.05) < 0.02 and hdr[3] == 1.0, hdr

print('TOON_ADDITIVE_SMOKE_OK', background, red, blue, both,
      double_intensity, white_background, on_white, sunlit, hdr)
