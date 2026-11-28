"""Verify material sidedness and unlit rendering in Blender 4.5.9."""

from pathlib import Path
import math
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
bpy.data.objects['Light'].hide_render = True
bpy.data.objects.remove(bpy.data.objects['Cube'], do_unlink=True)
bpy.ops.mesh.primitive_plane_add(size=2.0)
plane = bpy.context.object
material = toon_render.toon_nodes.create_material(plane)
surface = next(node for node in material.toon_tree.nodes
               if node.bl_idname == 'ToonSurfaceNode')
surface.inputs['Color'].default_value = (1.0, 1.0, 1.0, 1.0)
assert material.toon_double_sided is False
assert material.toon_unlit is False
assert material.toon_cast_shadow is True
assert material.toon_receive_shadow is True
assert material.toon_transmission_strength == 1.0


def render_center(name):
    path = Path(__file__).with_name('smoke_flags_' + name + '.png')
    scene.render.filepath = str(path)
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path), check_existing=False)
    offset = 4 * (48 * 96 + 48)
    color = tuple(image.pixels[offset:offset + 4])
    bpy.data.images.remove(image)
    print(name, tuple(round(value, 3) for value in color))
    return color


front_lit = render_center('front_lit')
material.toon_unlit = True
front_unlit = render_center('front_unlit')
assert front_unlit[0] > front_lit[0] * 1.3, (front_unlit, front_lit)

material.toon_unlit = False
plane.rotation_euler.x = math.pi
back_culled = render_center('back_culled')
material.toon_double_sided = True
back_visible = render_center('back_visible')
assert back_visible[0] > back_culled[0] * 1.3, (back_visible, back_culled)

material.toon_cast_shadow = False
material.toon_receive_shadow = False
material.toon_transmission_strength = 2.5
blend_path = Path(__file__).with_name('smoke_flags.blend')
material_name = material.name
bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
bpy.ops.wm.open_mainfile(filepath=str(blend_path))
assert bpy.data.materials[material_name].toon_double_sided is True
assert bpy.data.materials[material_name].toon_unlit is False
assert bpy.data.materials[material_name].toon_cast_shadow is False
assert bpy.data.materials[material_name].toon_receive_shadow is False
assert bpy.data.materials[material_name].toon_transmission_strength == 2.5
print('TOON_MATERIAL_FLAGS_SMOKE_OK')
