"""Check Color Adjust controls, alpha, material filter, and cascade order."""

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
scene.render.image_settings.color_mode = 'RGBA'
scene.toon_transparent = True
bpy.data.objects['Light'].hide_render = True
cube = bpy.data.objects['Cube']
material = toon_render.toon_nodes.create_material(cube)
material.toon_unlit = True
surface = next(node for node in material.toon_tree.nodes
               if node.bl_idname == 'ToonSurfaceNode')
surface.inputs['Color'].default_value = (0.2, 0.45, 0.75, 1.0)
world = scene.world


def render_pixels(name):
    path = Path(__file__).with_name('smoke_color_adjust_' + name + '.png')
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path), check_existing=False)
    pixels = tuple(image.pixels)
    bpy.data.images.remove(image)
    center = pixels[(48 * 96 + 48) * 4:(48 * 96 + 48) * 4 + 4]
    corner = pixels[:4]
    return center, corner


baseline, baseline_corner = render_pixels('baseline')
assert baseline[3] > 0.99 and baseline_corner[3] < 0.01
assert bpy.ops.toon_render.add_post_effect(effect_type='COLOR_ADJUST') == {'FINISHED'}
effect = world.toon_effects[-1]
assert effect.effect_type == 'COLOR_ADJUST' and effect.name == 'Color Adjust'
assert effect.adjust_brightness == 0.0
assert effect.adjust_contrast == 1.0
assert effect.adjust_saturation == 1.0
assert effect.adjust_luminance == 1.0
assert effect.adjust_gamma == 1.0
assert effect.adjust_tint == 0.0
assert tuple(effect.adjust_tint_color) == (1.0, 1.0, 1.0)
neutral, neutral_corner = render_pixels('neutral')
assert max(abs(a - b) for a, b in zip(neutral, baseline)) < 0.01
assert neutral_corner[3] == baseline_corner[3]

effect.adjust_brightness = 0.15
bright, _ = render_pixels('bright')
assert all(bright[i] > baseline[i] + 0.05 for i in range(3)), (baseline, bright)
effect.adjust_brightness = 0.0
effect.adjust_saturation = 0.0
gray, _ = render_pixels('gray')
assert max(gray[:3]) - min(gray[:3]) < 0.01, gray
effect.adjust_saturation = 1.0
effect.adjust_luminance = 0.0
black, _ = render_pixels('black')
assert max(black[:3]) < 0.01, black
effect.adjust_luminance = 1.0
effect.adjust_gamma = 2.0
gamma, _ = render_pixels('gamma')
assert all(gamma[i] > baseline[i] for i in range(3)), (baseline, gamma)
effect.adjust_gamma = 1.0
effect.adjust_tint_color = (1.0, 0.25, 0.25)
effect.adjust_tint = 1.0
tinted, tinted_corner = render_pixels('tinted')
assert abs(tinted[0] - baseline[0]) < 0.02, (baseline, tinted)
assert tinted[1] < baseline[1] - 0.1 and tinted[2] < baseline[2] - 0.1
assert tinted[3] == baseline[3] and tinted_corner[3] == baseline_corner[3]
effect.opacity = 0.0
zero_opacity, _ = render_pixels('zero_opacity')
assert max(abs(a - b) for a, b in zip(zero_opacity, baseline)) < 0.01
effect.opacity = 1.0

effect.limit_to_materials = True
item = effect.materials.add()
item.material = material
selected, selected_corner = render_pixels('selected')
assert selected[1] < baseline[1] - 0.1
assert selected_corner[3] == baseline_corner[3]
effect.materials.clear()
empty_selection, _ = render_pixels('empty_selection')
assert max(abs(a - b) for a, b in zip(empty_selection, baseline)) < 0.01
effect.limit_to_materials = False
effect.adjust_tint = 0.0
effect.adjust_brightness = 0.15

assert bpy.ops.toon_render.add_post_effect(effect_type='COLOR_ADJUST') == {'FINISHED'}
second = world.toon_effects[-1]
second.adjust_gamma = 2.0
first_then_second, _ = render_pixels('brightness_then_gamma')
world.toon_effects.move(0, 1)
second_then_first, _ = render_pixels('gamma_then_brightness')
assert max(abs(first_then_second[i] - second_then_first[i])
           for i in range(3)) > 0.01

surface.inputs['Alpha'].default_value = 0.5
half_alpha, half_corner = render_pixels('half_alpha')
assert 0.35 < half_alpha[3] < 0.65, half_alpha
assert half_corner[3] < 0.01
print('TOON_COLOR_ADJUST_SMOKE_OK', bpy.app.version_string,
      tuple(round(value, 3) for value in baseline),
      tuple(round(value, 3) for value in bright),
      tuple(round(value, 3) for value in gray))
