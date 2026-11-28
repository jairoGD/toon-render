"""Check that priority layers override physical depth in both render passes."""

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

red_obj = bpy.data.objects['Cube']
blue_obj = red_obj.copy()
blue_obj.data = red_obj.data.copy()
scene.collection.objects.link(blue_obj)
# Put blue behind red along the camera axis, while keeping their centers aligned.
blue_obj.location = -bpy.data.objects['Camera'].location.normalized() * 3.0

surfaces = []
for obj, color in ((red_obj, (1.0, 0.0, 0.0, 1.0)),
                   (blue_obj, (0.0, 0.0, 1.0, 1.0))):
    material = toon_render.toon_nodes.create_material(obj)
    surface = next(node for node in material.toon_tree.nodes
                   if node.bl_idname == 'ToonSurfaceNode')
    surface.inputs['Color'].default_value = color
    surfaces.append(surface)


def render_center(name):
    path = Path(__file__).with_name('smoke_priority_' + name + '.png')
    scene.render.filepath = str(path)
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path), check_existing=False)
    offset = 4 * (48 * 96 + 48)
    pixel = tuple(image.pixels[offset:offset + 4])
    bpy.data.images.remove(image)
    print(name, tuple(round(value, 3) for value in pixel))
    return pixel


red, blue = surfaces
for alpha in (0.5, 1.0):
    red.inputs['Alpha'].default_value = alpha
    blue.inputs['Alpha'].default_value = alpha
    red.render_priority = 10.0
    blue.render_priority = -10.0
    red_last = render_center(f'alpha_{alpha}_red_last')
    red.render_priority = -10.0
    blue.render_priority = 10.0
    blue_last = render_center(f'alpha_{alpha}_blue_last')
    assert red_last[0] > blue_last[0] + 0.05, (red_last, blue_last)
    assert blue_last[2] > red_last[2] + 0.05, (red_last, blue_last)

# A transparent object behind an opaque one must still appear on top at a
# higher priority; the previous opaque-first implementation failed this case.
red.inputs['Alpha'].default_value = 1.0
blue.inputs['Alpha'].default_value = 0.5
red.render_priority = 0.0
blue.render_priority = 10.0
blue_over_opaque = render_center('blend_over_opaque')
red.render_priority = 10.0
blue.render_priority = 0.0
opaque_over_blue = render_center('opaque_over_blend')
assert blue_over_opaque[2] > opaque_over_blue[2] + 0.05, (blue_over_opaque, opaque_over_blue)

red.inputs['Alpha'].default_value = 1.0
blue.inputs['Alpha'].default_value = 1.0
red.render_priority = 0.0
blue.render_priority = 0.0
same_priority = render_center('same_priority_depth')
assert same_priority[0] > same_priority[2] + 0.3, same_priority

print('TOON_PRIORITY_SMOKE_OK')
