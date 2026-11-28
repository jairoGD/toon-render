"""Compare opaque, slider alpha and Image Texture Alpha renders."""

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
lamp = bpy.data.objects['Light']
lamp.data.type = 'SUN'
lamp.data.energy = 1.0
lamp.rotation_euler = (0.0, 0.0, 0.0)
material = toon_render.toon_nodes.create_material(bpy.data.objects['Cube'])
tree = material.toon_tree
surface = next(node for node in tree.nodes if node.bl_idname == 'ToonSurfaceNode')
surface.inputs['Color'].default_value = (1.0, 1.0, 1.0, 1.0)


def render_case(name):
    path = Path(__file__).with_name('smoke_alpha_' + name + '.png')
    scene.render.filepath = str(path)
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path), check_existing=False)
    pixels = list(image.pixels)
    value = sum(pixels[::4]) + sum(pixels[1::4]) + sum(pixels[2::4])
    bpy.data.images.remove(image)
    print(name, round(value, 3))
    return value


surface.inputs['Alpha'].default_value = 1.0
opaque = render_case('opaque')
surface.inputs['Alpha'].default_value = 0.0
clear = render_case('clear')
surface.inputs['Alpha'].default_value = 0.5
half = render_case('half')
assert opaque > half > clear, (opaque, half, clear)

image = bpy.data.images.new('Quarter Alpha', width=4, height=4, alpha=True)
image.pixels[:] = (1.0, 1.0, 1.0, 0.25) * 16
image.update()
texture = tree.nodes.new('ToonImageTextureNode')
texture.image = image
tree.links.new(texture.outputs['Alpha'], surface.inputs['Alpha'])
quarter = render_case('image')
assert half > quarter > clear, (half, quarter, clear)

surface.blend_threshold = 0.3
blend_hidden = render_case('blend_hidden')
surface.blend_threshold = 0.1
blend_visible = render_case('blend_visible')
assert abs(blend_hidden - clear) < 1.0, (blend_hidden, clear)
assert abs(blend_visible - quarter) < 1.0, (blend_visible, quarter)
surface.transparency_overlap = False
surface.blend_threshold = 0.3
blend_no_overlap_hidden = render_case('blend_no_overlap_hidden')
assert abs(blend_no_overlap_hidden - clear) < 1.0, (blend_no_overlap_hidden, clear)
surface.transparency_overlap = True

surface.transparency_method = 'CUTOUT'
surface.cutout_threshold = 0.5
cutout_hidden = render_case('cutout_hidden')
surface.cutout_threshold = 0.1
cutout_visible = render_case('cutout_visible')
assert abs(cutout_hidden - clear) < 1.0, (cutout_hidden, clear)
assert cutout_visible > cutout_hidden * 1.03, (cutout_visible, cutout_hidden)

tree.links.remove(surface.inputs['Alpha'].links[0])
surface.inputs['Alpha'].default_value = 0.5
surface.transparency_method = 'BLEND'
surface.blend_threshold = 0.001
material.toon_double_sided = True
surface.transparency_overlap = True
overlap_on = render_case('overlap_on')
surface.transparency_overlap = False
overlap_off = render_case('overlap_off')
assert overlap_on > overlap_off * 1.005, (overlap_on, overlap_off)
print('TOON_ALPHA_SMOKE_OK')
