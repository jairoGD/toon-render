"""Ensure a material filter follows face slots within one mesh."""

from pathlib import Path
import sys
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
scene.render.resolution_x = 256
scene.render.resolution_y = 128
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
bpy.data.objects['Light'].hide_render = True
bpy.data.objects.remove(bpy.data.objects['Cube'], do_unlink=True)
camera = scene.camera
camera.location = (0.0, 0.0, 8.0)
camera.rotation_euler = (0.0, 0.0, 0.0)
camera.data.type = 'ORTHO'
camera.data.ortho_scale = 5.0

mesh = bpy.data.meshes.new('Two Face Mesh')
mesh.from_pydata(
    [(-2, -1, 0), (0, -1, 0), (0, 1, 0), (-2, 1, 0),
     (2, -1, 0), (2, 1, 0)],
    [], [(0, 1, 2, 3), (1, 4, 5, 2)])
obj = bpy.data.objects.new('Two Face Object', mesh)
scene.collection.objects.link(obj)
materials = []
for index in range(2):
    material = bpy.data.materials.new('Face Material ' + str(index))
    material.toon_unlit = True
    mesh.materials.append(material)
    materials.append(material)
mesh.polygons[1].material_index = 1

effect = scene.world.toon_effects.add()
effect.effect_type = 'OUTLINE'
effect.thickness = 1.0


def render(name):
    path = Path(__file__).with_name('smoke_outline_faces_' + name + '.png')
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path), check_existing=False)
    pixels = list(image.pixels)
    bpy.data.images.remove(image)
    return pixels


unfiltered = render('all')
assert toon_render.post_effects._append_material(effect, materials[0])
filtered = render('left')


def changed_in_strip(a, b, x0, x1):
    count = 0
    for y in range(32, 96):
        for x in range(x0, x1):
            index = (y * 256 + x) * 4
            if sum(abs(a[index + channel] - b[index + channel])
                   for channel in range(3)) > 0.05:
                count += 1
    return count


center = changed_in_strip(filtered, unfiltered, 125, 131)
right_edge = changed_in_strip(filtered, unfiltered, 224, 250)
print('OUTLINE_FACE_STRIPS', center, right_edge)
assert center > 40, center
assert right_edge > 40, right_edge
print('TOON_OUTLINE_FACES_SMOKE_OK')
