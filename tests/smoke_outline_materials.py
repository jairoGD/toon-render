"""Compare outlines selected by material on two separate objects."""

from pathlib import Path
import sys
import bpy
from mathutils import Vector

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
camera.location = (0.0, -10.0, 4.0)
camera.rotation_euler = (Vector((0.0, 0.0, 0.0)) - camera.location).to_track_quat('-Z', 'Y').to_euler()
camera.data.type = 'ORTHO'
camera.data.ortho_scale = 8.0

materials = []
for name, x in (('Left', -1.7), ('Right', 1.7)):
    bpy.ops.mesh.primitive_cube_add(location=(x, 0.0, 0.0))
    cube = bpy.context.object
    cube.name = name
    material = toon_render.toon_nodes.create_material(cube)
    material.name = name + ' Material'
    material.toon_unlit = True
    surface = next(node for node in material.toon_tree.nodes
                   if node.bl_idname == 'ToonSurfaceNode')
    surface.inputs['Color'].default_value = (0.9, 0.9, 0.9, 1.0)
    materials.append(material)

bpy.context.view_layer.update()
depsgraph = bpy.context.evaluated_depsgraph_get()
for index, x in enumerate((-1.7, 1.7)):
    picked = toon_render.post_effects._material_from_ray(
        scene, depsgraph, Vector((x, -10.0, 4.0)),
        Vector((0.0, 10.0, -4.0)).normalized())
    assert picked == materials[index], (picked, materials[index])

if scene.world is None:
    scene.world = bpy.data.worlds.new('Outline Material World')
effect = scene.world.toon_effects.add()
effect.effect_type = 'OUTLINE'
effect.thickness = 3.0
effect.opacity = 1.0


def render(name):
    path = Path(__file__).with_name('smoke_outline_materials_' + name + '.png')
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path), check_existing=False)
    pixels = list(image.pixels)
    bpy.data.images.remove(image)
    return pixels


effect.enabled = False
plain = render('plain')
effect.enabled = True
all_materials = render('all')
assert toon_render.post_effects._append_material(effect, materials[0])
assert not toon_render.post_effects._append_material(effect, materials[0])
left_only = render('left')
effect.materials[0].material = materials[1]
right_only = render('right')
effect.materials.clear()
empty = render('empty')


def differences(a, b):
    halves = [0, 0]
    for y in range(128):
        for x in range(256):
            index = (y * 256 + x) * 4
            delta = sum(abs(a[index + channel] - b[index + channel]) for channel in range(3))
            if delta > 0.05:
                halves[x >= 128] += 1
    return halves


all_changes = differences(all_materials, plain)
left_changes = differences(left_only, plain)
right_changes = differences(right_only, plain)
empty_changes = differences(empty, plain)
print('OUTLINE_MATERIAL_COUNTS', all_changes, left_changes,
      right_changes, empty_changes)
assert all_changes[0] > 50 and all_changes[1] > 50
assert left_changes[0] > 50 and left_changes[1] < 5
assert right_changes[1] > 50 and right_changes[0] < 5
assert sum(empty_changes) < 5
effect.materials.add().material = materials[0]
second_effect = scene.world.toon_effects.add()
second_effect.effect_type = 'OUTLINE'
second_effect.thickness = 3.0
assert toon_render.post_effects._append_material(second_effect, materials[1])
two_filtered = render('two_filtered')
assert sum(differences(two_filtered, all_materials)) < 5
scene.world.toon_effects.remove(1)
selected_name = materials[0].name
blend_path = str(Path(__file__).with_name('smoke_outline_materials.blend'))
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
bpy.ops.wm.open_mainfile(filepath=blend_path)
reloaded_effect = bpy.context.scene.world.toon_effects[0]
assert reloaded_effect.limit_to_materials
assert reloaded_effect.materials[0].material.name == selected_name
print('TOON_OUTLINE_MATERIALS_SMOKE_OK')
