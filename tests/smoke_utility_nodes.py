"""Exercise utility-node links in the full render and alpha/shadow paths."""

from pathlib import Path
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
bpy.data.objects['Light'].hide_render = True
cube = bpy.data.objects['Cube']
material = toon_render.toon_nodes.create_material(cube)
tree = material.toon_tree
surface = next(node for node in tree.nodes if node.bl_idname == 'ToonSurfaceNode')


def score():
    scene.render.filepath = str(Path(__file__).with_name('smoke_utility_nodes.png'))
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(scene.render.filepath, check_existing=False)
    pixels = list(image.pixels)
    bpy.data.images.remove(image)
    return round(sum(pixels[::4]) + sum(pixels[1::4]) + sum(pixels[2::4]), 2)


surface.inputs['Alpha'].default_value = 0.0
clear = score()
surface.inputs['Alpha'].default_value = 1.0
opaque = score()
assert opaque > clear + 50, (clear, opaque)

value = tree.nodes.new('ToonValueNode')
value.outputs['Value'].default_value = 0.5
tree.links.new(value.outputs['Value'], surface.inputs['Alpha'])
half = score()
assert clear < half < opaque, (clear, half, opaque)

rgb = tree.nodes.new('ToonRGBNode')
rgb.outputs['Color'].default_value = (1.0, 0.0, 0.0, 1.0)
tree.links.new(rgb.outputs['Color'], surface.inputs['Alpha'])
red_alpha = score()
assert clear < red_alpha < half, (clear, red_alpha, half)
red_image = bpy.data.images.new('RGB Alpha Source', width=2, height=2, alpha=True)
red_image.pixels[:] = [1.0, 0.0, 0.0, 1.0] * 4
red_image.update()
image_node = tree.nodes.new('ToonImageTextureNode')
image_node.image = red_image
tree.links.new(image_node.outputs['Color'], surface.inputs['Alpha'])
image_color_alpha = score()
assert abs(image_color_alpha - red_alpha) < 20, (image_color_alpha, red_alpha)

gradient = tree.nodes.new('ToonGradientNode')
tree.links.new(gradient.outputs['Fac'], surface.inputs['Alpha'])
gradient.inputs['Scale'].default_value = 0.5
gradient_small = score()
gradient.inputs['Scale'].default_value = 1.0
gradient_full = score()
assert gradient_small < gradient_full, (gradient_small, gradient_full)

ramp = tree.nodes.new('ToonColorRampNode')
tree.links.new(gradient.outputs['Fac'], ramp.inputs['Fac'])
tree.links.new(ramp.outputs['Color'], surface.inputs['Alpha'])
ramp.ramp_texture.color_ramp.elements[1].color = (1.0, 0.0, 0.0, 1.0)
ramp_red = score()
ramp.ramp_texture.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
ramp_white = score()
assert ramp_red < ramp_white, (ramp_red, ramp_white)

tree.links.new(ramp.outputs['Alpha'], surface.inputs['Alpha'])
ramp.ramp_texture.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 0.0)
ramp_alpha = score()
assert ramp_alpha < opaque, ramp_alpha

tree.links.new(value.outputs['Value'], surface.inputs['Alpha'])
mix = tree.nodes.new('ToonMixColorNode')
mix.inputs['A'].default_value = (0.2, 0.4, 0.7, 1.0)
mix.inputs['B'].default_value = (0.9, 0.3, 0.1, 1.0)
mix.inputs['Factor'].default_value = 0.5
tree.links.new(mix.outputs['Result'], surface.inputs['Color'])
scores = {}
for mode in toon_render.toon_graph.MIX_MODES:
    mix.blend_type = mode
    scores[mode] = score()
assert len(set(scores.values())) >= 12, scores

separate = tree.nodes.new('ToonSeparateColorNode')
combine = tree.nodes.new('ToonCombineColorNode')
tree.links.new(rgb.outputs['Color'], separate.inputs['Color'])
tree.links.new(separate.outputs['R'], combine.inputs['R'])
tree.links.new(separate.outputs['G'], combine.inputs['G'])
tree.links.new(separate.outputs['B'], combine.inputs['B'])
combine.inputs['Alpha'].default_value = 1.0
tree.links.new(combine.outputs['Color'], surface.inputs['Color'])
combined = score()
assert abs(combined - clear) > 10, (combined, clear)
math_node = tree.nodes.new('ToonMathNode')
math_node.operation = 'MULTIPLY'
tree.links.new(gradient.outputs['Fac'], math_node.inputs['Value'])
math_node.inputs['Value 2'].default_value = 0.5
tree.links.new(math_node.outputs['Result'], surface.inputs['Alpha'])
math_score = score()
assert abs(math_score - gradient_full) > 10, (math_score, gradient_full)
map_range = tree.nodes.new('ToonMapRangeNode')
tree.links.new(math_node.outputs['Result'], map_range.inputs['Value'])
map_range.inputs['From Max'].default_value = 0.5
tree.links.new(map_range.outputs['Result'], surface.inputs['Alpha'])
map_score = score()
assert abs(map_score - math_score) > 10, (map_score, math_score)
invert = tree.nodes.new('ToonInvertNode')
tree.links.new(combine.outputs['Color'], invert.inputs['Color'])
tree.links.new(invert.outputs['Color'], surface.inputs['Color'])
inverted = score()
assert abs(inverted - combined) > 10, (inverted, combined)
copied_tree = tree.copy()
copied_ramp = next(node for node in copied_tree.nodes
                   if node.bl_idname == 'ToonColorRampNode')
assert copied_ramp.ramp_texture != ramp.ramp_texture
print('UTILITY_NODES', clear, half, opaque, gradient_small, gradient_full,
      ramp_red, ramp_white, ramp_alpha, image_color_alpha,
      len(set(scores.values())), combined,
      math_score, map_score, inverted)
blend_mode = mix.blend_type
blend_path = str(Path(__file__).with_name('smoke_utility_nodes.blend'))
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
bpy.ops.wm.open_mainfile(filepath=blend_path)
reloaded = bpy.data.objects['Cube'].active_material.toon_tree
assert next(node for node in reloaded.nodes if node.bl_idname == 'ToonMixColorNode').blend_type == blend_mode
assert next(node for node in reloaded.nodes if node.bl_idname == 'ToonColorRampNode').ramp_texture
print('TOON_UTILITY_NODES_SMOKE_OK')
