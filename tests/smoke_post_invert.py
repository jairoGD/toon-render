"""Check normal and inverted material filters in final post rendering."""

from pathlib import Path
import sys
import tempfile

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
scene.view_settings.view_transform = 'Standard'
scene.render.resolution_x = 100
scene.render.resolution_y = 50
scene.render.resolution_percentage = 100
scene.toon_render_shadows = False
scene.camera.data.type = 'ORTHO'
scene.camera.data.ortho_scale = 5.0
scene.camera.location = (0.0, 0.0, 8.0)
scene.camera.rotation_euler = (0.0, 0.0, 0.0)
world = scene.world
world.toon_background_color = (0.04, 0.04, 0.04)
cube = bpy.data.objects['Cube']
cube.location = (-1.2, 0.0, 0.0)
cube.scale = (0.45, 0.45, 0.45)
other = cube.copy()
other.data = cube.data.copy()
scene.collection.objects.link(other)
other.location.x = 1.2


def toon_material(name, color):
    material = bpy.data.materials.new(name)
    tree = bpy.data.node_groups.new(name, 'ToonRenderNodeTree')
    material.toon_tree = tree
    material.toon_unlit = True
    surface = tree.nodes.new('ToonSurfaceNode')
    output = tree.nodes.new('ToonMaterialOutputNode')
    tree.links.new(surface.outputs['Shader'], output.inputs['Surface'])
    surface.inputs['Color'].default_value = (*color, 1.0)
    return material


red = toon_material('Red', (0.3, 0.1, 0.1))
blue = toon_material('Blue', (0.1, 0.1, 0.3))
cube.data.materials.clear()
cube.data.materials.append(red)
other.data.materials.clear()
other.data.materials.append(blue)
effect = world.toon_effects.add()
effect.effect_type = 'COLOR_ADJUST'
effect.adjust_brightness = 0.3
effect.limit_to_materials = True
effect.materials.add().material = red


def pixel(path, x, y):
    image = bpy.data.images.load(str(path), check_existing=False)
    try:
        values = np.empty(4, dtype=np.float32)
        start = (y * image.size[0] + x) * 4
        values[:] = image.pixels[start:start + 4]
        return values
    finally:
        bpy.data.images.remove(image)


with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)

    def render(name):
        path = root / name
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        return (pixel(path, 26, 25), pixel(path, 74, 25),
                pixel(path, 50, 25))

    effect.enabled = False
    base = render('base.png')
    effect.enabled = True
    selected = render('selected.png')
    effect.invert_materials = True
    inverted = render('inverted.png')
    assert np.linalg.norm(selected[0][:3] - base[0][:3]) > 0.05
    assert np.linalg.norm(selected[1][:3] - base[1][:3]) < 0.01
    assert np.linalg.norm(inverted[0][:3] - base[0][:3]) < 0.01
    assert np.linalg.norm(inverted[1][:3] - base[1][:3]) > 0.05
    assert np.linalg.norm(inverted[2][:3] - base[2][:3]) < 0.01

    effect.materials.clear()
    all_materials = render('empty_inverted.png')
    assert np.linalg.norm(all_materials[0][:3] - base[0][:3]) > 0.05
    assert np.linalg.norm(all_materials[1][:3] - base[1][:3]) > 0.05
    assert np.linalg.norm(all_materials[2][:3] - base[2][:3]) < 0.01
    effect.limit_to_materials = False
    whole_image = render('filter_disabled.png')
    assert np.linalg.norm(whole_image[2][:3] - base[2][:3]) > 0.05
    effect.limit_to_materials = True
    effect.materials.add().material = red

    for kind in ('OUTLINE', 'MOSAIC', 'AO', 'TRANSMISSION'):
        effect.effect_type = kind
        render(kind.lower() + '.png')

print('TOON_POST_INVERT_OK', bpy.app.version_string)
