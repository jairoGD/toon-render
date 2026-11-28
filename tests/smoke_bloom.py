"""Render smoke test for Tint modes and emissive Bloom."""

from pathlib import Path
import sys
import tempfile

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
surface.inputs['Color'].default_value = (0.2, 0.3, 0.4, 1.0)
world = scene.world


with tempfile.TemporaryDirectory() as folder:
    def render(name):
        path = Path(folder) / (name + '.png')
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(str(path), check_existing=False)
        pixels = tuple(image.pixels)
        bpy.data.images.remove(image)
        return (pixels[(48 * 96 + 48) * 4:(48 * 96 + 48) * 4 + 4],
                pixels[(48 * 96 + 28) * 4:(48 * 96 + 28) * 4 + 4])

    base, side_base = render('base')
    assert bpy.ops.toon_render.add_post_effect(effect_type='COLOR_ADJUST') == {'FINISHED'}
    tint = world.toon_effects[-1]
    tint.adjust_tint_color = (0.8, 0.25, 0.1)
    tint.adjust_tint = 1.0
    results = {}
    for mode in ('MIX', 'MULTIPLY', 'OVERLAY', 'BURN', 'DODGE', 'ADD',
                 'SCREEN', 'SOFT_LIGHT', 'HARD_LIGHT', 'DIFFERENCE', 'SUBTRACT'):
        tint.adjust_tint_mode = mode
        results[mode] = render('tint_' + mode)[0]
        assert all(value >= 0.0 for value in results[mode][:3]), (mode, results[mode])
    assert results['ADD'][0] > results['MULTIPLY'][0] + 0.1
    assert results['MIX'][0] > results['MULTIPLY'][0] + 0.1
    assert results['BURN'][0] < results['DODGE'][0]
    tint.enabled = False

    surface.inputs['Emissive'].default_value = (0.0, 0.0, 0.0, 1.0)
    assert bpy.ops.toon_render.add_post_effect(effect_type='BLOOM') == {'FINISHED'}
    bloom = world.toon_effects[-1]
    assert bloom.name == 'Bloom'
    no_emission, no_emission_side = render('no_emission')
    assert max(abs(no_emission[i] - base[i]) for i in range(3)) < 0.02
    assert max(no_emission_side[:3]) < 0.02
    surface.inputs['Emissive'].default_value = (0.8, 0.1, 0.0, 1.0)
    bloom.enabled = False
    direct, direct_side = render('direct_emission')
    bloom.enabled = True
    glow, glow_side = render('glow')
    assert glow[0] > no_emission[0] + 0.1, (no_emission, glow)
    assert glow_side[0] > no_emission_side[0] + 0.01, (glow_side, no_emission_side)
    assert glow_side[3] > no_emission_side[3] + 0.01
    bloom.bloom_strength = 0.0
    no_glow, no_glow_side = render('no_glow')
    assert no_glow_side[0] < glow_side[0] - 0.01, (direct_side, no_glow_side, glow_side)
    assert no_glow_side[3] == direct_side[3]
    bloom.bloom_strength = 1.0
    image = bpy.data.images.new('Emission Mask Test', width=2, height=2, alpha=True)
    texture = material.toon_tree.nodes.new('ToonImageTextureNode')
    texture.image = image
    material.toon_tree.links.new(texture.outputs['Color'], surface.inputs['Emissive'])
    image.pixels[:] = (0.0, 0.0, 0.0, 1.0) * 4
    image.update()
    masked_black, masked_black_side = render('masked_black')
    assert max(masked_black_side[:3]) < 0.01, masked_black_side
    image.pixels[:] = (1.0, 0.0, 0.0, 0.0) * 4
    image.update()
    masked_alpha, masked_alpha_side = render('masked_alpha')
    assert max(masked_alpha_side[:3]) < 0.01, masked_alpha_side
    image.pixels[:] = (1.0, 0.0, 0.0, 1.0) * 4
    image.update()
    masked_red, masked_red_side = render('masked_red')
    assert masked_red_side[0] > masked_black_side[0] + 0.01
    assert masked_red[0] > masked_black[0] + 0.1
    bloom.bloom_radius = 1024.0
    assert bloom.bloom_radius == 1024.0
    broad, broad_side = render('broad_radius')
    assert broad_side[0] > masked_black_side[0] + 0.01, broad_side
    print('TOON_BLOOM_SMOKE_OK', bpy.app.version_string,
          tuple(round(x, 3) for x in base),
          tuple(round(x, 3) for x in glow_side))
