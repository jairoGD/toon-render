"""Render camera-depth contact and Fresnel masks in Blender."""

from pathlib import Path
import sys
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
scene.view_settings.view_transform = 'Standard'
scene.render.resolution_x = scene.render.resolution_y = 96
scene.render.resolution_percentage = 100
cube = bpy.data.objects['Cube']
receiver = toon_render.toon_nodes.create_material(cube)
receiver.toon_unlit = True
tree = receiver.toon_tree
surface = next(n for n in tree.nodes if n.bl_idname == 'ToonSurfaceNode')
mask = tree.nodes.new('ToonZDepthNode')
mask.distance = 2.0
tree.links.new(mask.outputs['Fac'], surface.inputs['Color'])

bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.5,
                                     location=(0.0, -1.65, 0.0))
sphere = bpy.context.object
sphere_material = toon_render.toon_nodes.create_material(sphere)
sphere_material.toon_unlit = True
sphere_surface = next(n for n in sphere_material.toon_tree.nodes
                      if n.bl_idname == 'ToonSurfaceNode')
sphere_surface.inputs['Color'].default_value = (0.0, 0.0, 0.0, 1.0)


def brightness(name):
    path = Path(__file__).with_name('smoke_z_depth_' + name + '.png')
    scene.render.filepath = str(path)
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path), check_existing=False)
    values = tuple(image.pixels)
    bpy.data.images.remove(image)
    path.unlink()
    result = sum(values[::4])
    print(name, round(result, 3))
    return result


sphere.hide_render = True
far = brightness('far')
sphere.hide_render = False
near = brightness('near')
assert near > far + 5.0, (far, near)
mask.expand = 0
tight = brightness('tight')
assert near > tight + 1.0, (tight, near)
mask.expand = 2
mask.distance = 0.01
short = brightness('short')
assert short < near - 5.0, (short, near)
sphere.hide_render = True
fresnel = tree.nodes.new('ToonFresnelNode')
tree.links.new(fresnel.outputs['Fac'], surface.inputs['Color'])
fresnel.inputs['Power'].default_value = 1.0
low_power = brightness('fresnel_power_1')
fresnel.inputs['Power'].default_value = 4.0
high_power = brightness('fresnel_power_4')
assert low_power > high_power + 5.0, (low_power, high_power)
print('TOON_Z_DEPTH_FRESNEL_SMOKE_OK')
