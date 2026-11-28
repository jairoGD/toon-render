"""Check that a ground plane appears only where a Sun shadow falls."""

from pathlib import Path
import math
import sys
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
scene.render.resolution_x = 128
scene.render.resolution_y = 128
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
bpy.data.objects['Light'].hide_render = True

cube = bpy.data.objects['Cube']
toon_render.toon_nodes.create_material(cube)
bpy.ops.mesh.primitive_plane_add(size=10.0, location=(0.0, 0.0, -1.5))
ground = bpy.context.object
material = toon_render.toon_nodes.create_material(ground)
material.toon_unlit = True
material.toon_cast_shadow = False
tree = material.toon_tree
surface = next(n for n in tree.nodes if n.bl_idname == 'ToonSurfaceNode')
output = next(n for n in tree.nodes if n.bl_idname == 'ToonMaterialOutputNode')
surface.inputs['Color'].default_value = (1.0, 1.0, 1.0, 1.0)
mask = tree.nodes.new('ToonShadowMaskNode')
tree.links.new(mask.outputs['Fac'], output.inputs['Alpha'])
rgb = tree.nodes.new('ToonRGBNode')
rgb.outputs['Color'].default_value = (1.0, 1.0, 1.0, 1.0)
tree.links.new(rgb.outputs['Color'], output.inputs['Color'])
graph = toon_render._material_surface(material)[0]
assert graph.uses_shadow_mask and not graph.needs_lighting and graph.dynamic_alpha

sun_data = bpy.data.lights.new('Mask Sun', 'SUN')
sun = bpy.data.objects.new('Mask Sun', sun_data)
scene.collection.objects.link(sun)
sun.rotation_euler = (math.radians(30), math.radians(-35), 0.0)
sun_data.energy = 2.0
sun_data.toon_shadow_resolution = '512'
sun_data.toon_shadow_size = 20.0
sun_data.toon_shadow_distance = 30.0


def render_sum(name):
    path = Path(__file__).with_name('smoke_shadow_mask_' + name + '.png')
    scene.render.filepath = str(path)
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path), check_existing=False)
    pixels = list(image.pixels)
    bpy.data.images.remove(image)
    return sum(pixels[::4]) + sum(pixels[1::4]) + sum(pixels[2::4])


sun_data.toon_shadow_enabled = False
no_shadow = render_sum('no_shadow')
sun_data.toon_shadow_enabled = True
with_shadow = render_sum('with_shadow')
assert with_shadow > no_shadow + 20.0, (no_shadow, with_shadow)
cube.active_material.toon_cast_shadow = False
no_caster = render_sum('no_caster')
assert abs(no_caster - no_shadow) < 3.0, (no_shadow, no_caster)

cube.active_material.toon_cast_shadow = True
sun.hide_render = True
for kind in ('SPOT', 'POINT'):
    light_data = bpy.data.lights.new('Mask ' + kind, kind)
    light = bpy.data.objects.new('Mask ' + kind, light_data)
    scene.collection.objects.link(light)
    light.location = (0.0, 0.0, 6.0)
    light_data.energy = 200.0
    light_data.toon_shadow_resolution = '256'
    light_data.toon_shadow_distance = 20.0
    if kind == 'SPOT':
        light_data.spot_size = 1.6
    light_data.toon_shadow_enabled = True
    value = render_sum(kind.lower())
    assert value > no_shadow + 20.0, (kind, no_shadow, value)
    light.hide_render = True

print('TOON_SHADOW_MASK_SMOKE_OK', no_shadow, with_shadow, no_caster)
