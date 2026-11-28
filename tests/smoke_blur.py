"""Measure pixel-space Blur on a texture and exercise nested Blur passes."""

from pathlib import Path
import sys
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
scene.view_settings.view_transform = 'Standard'
scene.render.resolution_x = 128
scene.render.resolution_y = 128
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
cube = bpy.data.objects['Cube']
material = toon_render.toon_nodes.create_material(cube)
tree = material.toon_tree
output = next(n for n in tree.nodes if n.bl_idname == 'ToonMaterialOutputNode')

checker = bpy.data.images.new('Blur Checker', width=32, height=32, alpha=True)
pixels = []
for y in range(32):
    for x in range(32):
        value = float(((x // 4) + (y // 4)) % 2)
        pixels.extend((value, value, value, 1.0))
checker.pixels[:] = pixels
checker.update()
texture = tree.nodes.new('ToonImageTextureNode')
texture.image = checker
blur = tree.nodes.new('ToonBlurNode')
tree.links.new(texture.outputs['Color'], blur.inputs['Color'])
tree.links.new(blur.outputs['Color'], output.inputs['Color'])


def render_case(name):
    path = Path(__file__).with_name('smoke_blur_' + name + '.png')
    scene.render.filepath = str(path)
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path), check_existing=False)
    values = list(image.pixels)
    bpy.data.images.remove(image)
    path.unlink()
    sample = [values[(y * 128 + x) * 4]
              for y in range(48, 80) for x in range(48, 80)]
    mean = sum(sample) / len(sample)
    variance = sum((value - mean) ** 2 for value in sample) / len(sample)
    print(name, round(mean, 4), round(variance, 4))
    return variance


blur.radius = 0.0
sharp = render_case('sharp')
blur.radius = 8.0
blur.samples = '7'
soft = render_case('soft')
assert soft < sharp * 0.8, (sharp, soft)

blur2 = tree.nodes.new('ToonBlurNode')
blur2.radius = 6.0
tree.links.new(blur.outputs['Color'], blur2.inputs['Color'])
tree.links.new(blur2.outputs['Color'], output.inputs['Color'])
nested = render_case('nested')
assert nested < sharp, (sharp, nested)

effect = scene.world.toon_effects.add()
effect.effect_type = 'MOSAIC'
render_case('mosaic')
tree.links.new(blur2.outputs['Color'], output.inputs['Alpha'])
effect.effect_type = 'OUTLINE'
render_case('outline_alpha')
tree.links.remove(output.inputs['Alpha'].links[0])
scene.world.toon_effects.remove(0)
shader_to_rgb = tree.nodes.new('ToonShaderToRGBNode')
surface = next(n for n in tree.nodes if n.bl_idname == 'ToonSurfaceNode')
tree.links.new(surface.outputs['Shader'], shader_to_rgb.inputs['Shader'])
tree.links.new(shader_to_rgb.outputs['Color'], blur.inputs['Color'])
render_case('shader_to_rgb')
print('TOON_BLUR_SMOKE_OK')
