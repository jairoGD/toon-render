"""Verify Mosaic pixelation, opacity, material filtering and effect stacking."""

from pathlib import Path
import math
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
for name, x, color in (('Left', -1.7, (0.9, 0.3, 0.1, 1.0)),
                       ('Right', 1.7, (0.1, 0.4, 0.9, 1.0))):
    bpy.ops.mesh.primitive_cube_add(location=(x, 0.0, 0.0))
    material = toon_render.toon_nodes.create_material(bpy.context.object)
    material.toon_unlit = True
    surface = next(n for n in material.toon_tree.nodes if n.bl_idname == 'ToonSurfaceNode')
    surface.inputs['Color'].default_value = color
    materials.append(material)

if scene.world is None:
    scene.world = bpy.data.worlds.new('Mosaic World')
assert bpy.ops.toon_render.add_post_effect(effect_type='MOSAIC') == {'FINISHED'}
effect = scene.world.toon_effects[0]
assert effect.effect_type == 'MOSAIC'
effect.pixel_size = 16
effect.opacity = 1.0


def render(name):
    path = Path(__file__).with_name('smoke_mosaic_' + name + '.png')
    scene.render.filepath = str(path)
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path), check_existing=False)
    pixels = list(image.pixels)
    bpy.data.images.remove(image)
    return pixels


def differences(a, b):
    halves = [0, 0]
    for y in range(128):
        for x in range(256):
            index = (y * 256 + x) * 4
            if sum(abs(a[index + c] - b[index + c]) for c in range(3)) > 0.05:
                halves[x >= 128] += 1
    return halves


effect.enabled = False
plain = render('plain')
effect.enabled = True
whole = render('whole')
effect.pixel_size = 1
one_pixel = render('one_pixel')
assert sum(differences(one_pixel, plain)) == 0
effect.pixel_size = 16
effect.opacity = 0.0
zero_opacity = render('zero_opacity')
assert sum(differences(zero_opacity, plain)) == 0
effect.opacity = 1.0

assert toon_render.post_effects._append_material(effect, materials[0])
left = render('left')
effect.materials[0].material = materials[1]
right = render('right')
effect.materials.clear()
empty = render('empty')
assert sum(differences(empty, plain)) == 0
whole_changes = differences(whole, plain)
left_changes = differences(left, plain)
right_changes = differences(right, plain)
assert min(whole_changes) > 40, whole_changes
assert left_changes[0] > 40 and left_changes[1] == 0, left_changes
assert right_changes[1] > 40 and right_changes[0] == 0, right_changes

effect.limit_to_materials = False
assert bpy.ops.toon_render.add_post_effect(effect_type='OUTLINE') == {'FINISHED'}
stacked = render('stacked')
assert sum(differences(stacked, whole)) > 40

scene.world.toon_effects.remove(1)
effect = scene.world.toon_effects[0]
assert toon_render.post_effects._append_material(effect, materials[0])
bpy.ops.mesh.primitive_plane_add(size=2.4, location=(-1.7, -1.5, 0.0),
                                 rotation=(math.pi / 2, 0.0, 0.0))
overlay_material = toon_render.toon_nodes.create_material(bpy.context.object)
overlay_surface = next(n for n in overlay_material.toon_tree.nodes
                       if n.bl_idname == 'ToonSurfaceNode')
overlay_surface.inputs['Color'].default_value = (0.1, 0.9, 0.1, 1.0)
overlay_surface.inputs['Alpha'].default_value = 0.8
effect.enabled = False
overlay_plain = render('overlay_plain')
effect.enabled = True
effect.occlusion_alpha_threshold = 0.1
overlay_blocked = render('overlay_blocked')
effect.occlusion_alpha_threshold = 0.9
overlay_revealed = render('overlay_revealed')
blocked_changes = differences(overlay_blocked, overlay_plain)
revealed_changes = differences(overlay_revealed, overlay_plain)
print('MOSAIC_OCCLUSION_COUNTS', blocked_changes, revealed_changes)
assert revealed_changes[0] > blocked_changes[0] + 40, (
    blocked_changes, revealed_changes)
assert blocked_changes[1] == revealed_changes[1] == 0

overlay_tree = overlay_material.toon_tree
overlay_output = next(n for n in overlay_tree.nodes if n.bl_idname == 'ToonMaterialOutputNode')
additive = overlay_tree.nodes.new('ToonAdditiveNode')
additive.inputs['Color'].default_value = (0.1, 0.9, 0.1, 0.8)
overlay_tree.links.new(additive.outputs['Shader'], overlay_output.inputs['Surface'])
assert toon_render._material_surface(overlay_material)[1] == 'ADDITIVE'
effect.enabled = False
additive_plain = render('additive_plain')
effect.enabled = True
effect.occlusion_alpha_threshold = 0.1
additive_blocked = render('additive_blocked')
effect.occlusion_alpha_threshold = 0.9
additive_revealed = render('additive_revealed')
additive_low = differences(additive_blocked, additive_plain)
additive_high = differences(additive_revealed, additive_plain)
assert additive_high[0] > additive_low[0] + 40, (additive_low, additive_high)
assert additive_low[1] == additive_high[1] == 0

additive.inputs['Color'].default_value = (0.1, 0.9, 0.1, 1.0)
overlay_output.inputs['Alpha'].default_value = 0.8
effect.enabled = False
output_alpha_plain = render('additive_output_alpha_plain')
effect.enabled = True
effect.occlusion_alpha_threshold = 0.1
output_alpha_blocked = render('additive_output_alpha_blocked')
effect.occlusion_alpha_threshold = 0.9
output_alpha_revealed = render('additive_output_alpha_revealed')
output_low = differences(output_alpha_blocked, output_alpha_plain)
output_high = differences(output_alpha_revealed, output_alpha_plain)
print('MOSAIC_ADDITIVE_OUTPUT_ALPHA_COUNTS', output_low, output_high)
assert output_high[0] > output_low[0] + 40, (output_low, output_high)
assert output_low[1] == output_high[1] == 0

effect.materials[0].material = overlay_material
effect.enabled = False
selected_additive_plain = render('selected_additive_plain')
effect.enabled = True
selected_additive = render('selected_additive')
selected_additive_changes = differences(selected_additive, selected_additive_plain)
print('MOSAIC_SELECTED_ADDITIVE_COUNTS', selected_additive_changes)
assert selected_additive_changes[0] > 40 and selected_additive_changes[1] == 0, (
    selected_additive_changes)

print('TOON_MOSAIC_SMOKE_OK', whole_changes, left_changes, right_changes)
