"""Check Outline occlusion threshold with Blend and Additive overlays."""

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

bpy.ops.mesh.primitive_cube_add(location=(-1.7, 0.0, 0.0))
cube = bpy.context.object
cube_material = toon_render.toon_nodes.create_material(cube)
cube_material.toon_unlit = True
bpy.ops.mesh.primitive_plane_add(size=2.4, location=(-1.7, -1.5, 0.0),
                                 rotation=(math.pi / 2, 0.0, 0.0))
overlay_material = toon_render.toon_nodes.create_material(bpy.context.object)
surface = next(n for n in overlay_material.toon_tree.nodes
               if n.bl_idname == 'ToonSurfaceNode')
surface.inputs['Alpha'].default_value = 0.8

if scene.world is None:
    scene.world = bpy.data.worlds.new('Outline Occlusion World')
effect = scene.world.toon_effects.add()
effect.effect_type = 'OUTLINE'
effect.thickness = 3.0
assert toon_render.post_effects._append_material(effect, cube_material)


def render(name):
    path = Path(__file__).with_name('smoke_outline_occlusion_' + name + '.png')
    scene.render.filepath = str(path)
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path), check_existing=False)
    pixels = list(image.pixels)
    bpy.data.images.remove(image)
    return pixels


def changed_pixels(a, b):
    count = 0
    for index in range(0, len(a), 4):
        if sum(abs(a[index + c] - b[index + c]) for c in range(3)) > 0.05:
            count += 1
    return count


for mode in ('blend', 'additive'):
    if mode == 'additive':
        output = next(n for n in overlay_material.toon_tree.nodes
                      if n.bl_idname == 'ToonMaterialOutputNode')
        additive = overlay_material.toon_tree.nodes.new('ToonAdditiveNode')
        additive.inputs['Color'].default_value = (0.2, 0.2, 0.2, 0.8)
        overlay_material.toon_tree.links.new(additive.outputs['Shader'], output.inputs['Surface'])
    effect.enabled = False
    plain = render(mode + '_plain')
    effect.enabled = True
    effect.occlusion_alpha_threshold = 0.1
    blocked = render(mode + '_blocked')
    effect.occlusion_alpha_threshold = 0.9
    revealed = render(mode + '_revealed')
    low = changed_pixels(blocked, plain)
    high = changed_pixels(revealed, plain)
    print('OUTLINE_OCCLUSION', mode, low, high)
    assert high > low + 50, (mode, low, high)

mosaic = scene.world.toon_effects.add()
mosaic.effect_type = 'MOSAIC'
mosaic.pixel_size = 16
mosaic.occlusion_alpha_threshold = 0.1
assert toon_render.post_effects._append_material(mosaic, cube_material)
stacked = render('stacked_thresholds')
assert len(stacked) == len(plain)

scene.world.toon_effects.remove(1)
effect = scene.world.toon_effects[0]
effect.materials[0].material = overlay_material
effect.enabled = False
selected_plain = render('selected_additive_plain')
effect.enabled = True
selected_outline = render('selected_additive')
assert changed_pixels(selected_outline, selected_plain) > 50

print('TOON_OUTLINE_OCCLUSION_SMOKE_OK')
