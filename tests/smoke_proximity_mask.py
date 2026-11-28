"""Verify Proximity Mask reacts to nearby geometry and its alpha."""

from pathlib import Path
import sys
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
scene.view_settings.view_transform = 'Standard'
scene.render.resolution_x = 96
scene.render.resolution_y = 96
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
cube = bpy.data.objects['Cube']
receiver = toon_render.toon_nodes.create_material(cube)
receiver.toon_unlit = True
tree = receiver.toon_tree
surface = next(n for n in tree.nodes if n.bl_idname == 'ToonSurfaceNode')
mask = tree.nodes.new('ToonProximityMaskNode')
mask.distance = 2.0
mask.projection_direction = (1.0, 1.0, 0.0)
mask.projection_resolution = '256'
tree.links.new(mask.outputs['Fac'], surface.inputs['Color'])

bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.5,
                                     location=(0.0, -1.65, 0.0))
sphere = bpy.context.object
sphere_material = toon_render.toon_nodes.create_material(sphere)
sphere_material.toon_unlit = True
sphere_surface = next(n for n in sphere_material.toon_tree.nodes
                      if n.bl_idname == 'ToonSurfaceNode')
sphere_surface.inputs['Color'].default_value = (0.0, 0.0, 0.0, 1.0)


def render_case(name):
    path = Path(__file__).with_name('smoke_proximity_' + name + '.png')
    scene.render.filepath = str(path)
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path), check_existing=False)
    values = list(image.pixels)
    bpy.data.images.remove(image)
    path.unlink()
    brightness = sum(values[::4])
    print(name, round(brightness, 3))
    return brightness


sphere.hide_render = True
far = render_case('far')
sphere.hide_render = False
near = render_case('near')
assert near > far + 10.0, (far, near)
color_only_effect = scene.world.toon_effects.add()
color_only_effect.effect_type = 'OUTLINE'
render_case('outline_color_only')
color_only_effect.effect_type = 'MOSAIC'
render_case('mosaic_color_only')
scene.world.toon_effects.remove(0)
mask.filter_materials = True
entry = mask.materials.add()
entry.material = receiver
previous_count = len(mask.materials)
bpy.ops.toon_render.add_proximity_material(tree_name=tree.name, node_name=mask.name)
assert len(mask.materials) == previous_count + 1
bpy.ops.toon_render.remove_proximity_material(tree_name=tree.name, node_name=mask.name)
assert len(mask.materials) == previous_count
filtered_out = render_case('filtered_out')
entry.material = sphere_material
filtered_in = render_case('filtered_in')
assert filtered_in > filtered_out + 10.0, (filtered_out, filtered_in)
mask.filter_materials = False
mask.distance = 0.1
short_range = render_case('short_range')
assert short_range < near - 10.0, (short_range, near)
mask.distance = 2.0

sphere_surface.inputs['Alpha'].default_value = 0.0
clear = render_case('clear')
assert abs(clear - far) < 5.0, (far, clear)
sphere_surface.inputs['Alpha'].default_value = 0.5
half = render_case('half')
assert clear + 10.0 < half < near, (clear, half, near)

image = bpy.data.images.new('Proximity Alpha', width=2, height=2, alpha=True)
image.pixels[:] = (1.0, 1.0, 1.0, 0.5) * 4
image.update()
texture = sphere_material.toon_tree.nodes.new('ToonImageTextureNode')
texture.image = image
sphere_material.toon_tree.links.new(texture.outputs['Alpha'], sphere_surface.inputs['Alpha'])
textured = render_case('texture')
assert abs(textured - half) < max(5.0, half * 0.1), (half, textured)

blur = tree.nodes.new('ToonBlurNode')
blur.radius = 4.0
tree.links.new(mask.outputs['Fac'], blur.inputs['Color'])
tree.links.new(blur.outputs['Color'], surface.inputs['Color'])
sphere.hide_render = True
blur_far = render_case('blur_far')
sphere.hide_render = False
blur_near = render_case('blur_near')
assert blur_near > blur_far + 10.0, (blur_far, blur_near)

tree.links.new(mask.outputs['Fac'], surface.inputs['Alpha'])
surface.inputs['Color'].default_value = (1.0, 1.0, 1.0, 1.0)
effect = scene.world.toon_effects.add()
effect.effect_type = 'OUTLINE'
render_case('outline_alpha')
effect.effect_type = 'MOSAIC'
render_case('mosaic_alpha')
print('TOON_PROXIMITY_MASK_SMOKE_OK')
