"""Compare Sun shadows at 30 and 100 world units with a large map."""

from pathlib import Path
import math
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
scene.render.resolution_x = 256
scene.render.resolution_y = 256
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
bpy.data.objects['Light'].hide_render = True
cube = bpy.data.objects['Cube']
cube.location.z = 0.0
caster = toon_render.toon_nodes.create_material(cube)
bpy.ops.mesh.primitive_plane_add(size=10.0, location=(0.0, 0.0, -1.5))
toon_render.toon_nodes.create_material(bpy.context.object)
sun_data = bpy.data.lights.new('Distance Sun', 'SUN')
sun = bpy.data.objects.new('Distance Sun', sun_data)
scene.collection.objects.link(sun)
sun.rotation_euler = (math.radians(30), math.radians(-35), 0.0)
sun_data.energy = 2.0
sun_data.toon_shadow_resolution = '2048'
sun_data.toon_shadow_enabled = True


def render_case(name):
    path = Path(__file__).with_name('smoke_cascade_distance_' + name + '.png')
    scene.render.filepath = str(path)
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path), check_existing=False)
    pixels = tuple(image.pixels)
    bpy.data.images.remove(image)
    return pixels


sun_data.toon_shadow_enabled = False
unshadowed = render_case('without')
sun_data.toon_shadow_enabled = True
sun_data.toon_shadow_distance = 30.0
at_30 = render_case('at_30')
sun_data.toon_shadow_distance = 100.0
at_100 = render_case('at_100')
caster.toon_cast_shadow = False
no_caster = render_case('no_caster_100')

def drop(image):
    return sum(a - b for a, b in zip(unshadowed, image))

drop_30 = drop(at_30)
drop_100 = drop(at_100)
assert drop_30 > 100.0 and drop_100 > 100.0, (drop_30, drop_100)
assert 0.7 < drop_100 / drop_30 < 1.3, (drop_30, drop_100)
assert max(abs(a - b) for a, b in zip(unshadowed, no_caster)) < 0.01
print('TOON_CASCADE_DISTANCE_SMOKE_OK', bpy.app.version_string,
      round(drop_30, 2), round(drop_100, 2))
