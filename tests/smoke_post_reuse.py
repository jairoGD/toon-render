"""Check that equal AO masks are reused without changing the final image."""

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
scene.render.resolution_x = 48
scene.render.resolution_y = 48
scene.render.resolution_percentage = 100
scene.toon_render_shadows = False
world = scene.world
first = world.toon_effects.add()
first.effect_type = 'AO'
first.ao_color = (0.1, 0.0, 0.0)
second = world.toon_effects.add()
second.effect_type = 'AO'
second.ao_color = (0.0, 0.1, 0.0)
second.opacity = 0.6

engine = toon_render.ToonRenderEngine
original_mask = engine._draw_contact_mask
original_key = engine._ao_mask_key
calls = []


def counted_mask(self, *args, **kwargs):
    calls.append(args[2].effect_type)
    return original_mask(self, *args, **kwargs)


def render_pixels(path):
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path), check_existing=False)
    try:
        pixels = np.empty(len(image.pixels), dtype=np.float32)
        image.pixels.foreach_get(pixels)
        return pixels
    finally:
        bpy.data.images.remove(image)


engine._draw_contact_mask = counted_mask
try:
    with tempfile.TemporaryDirectory() as folder:
        shared = render_pixels(Path(folder) / 'shared.png')
        assert calls == ['AO'], calls
        calls.clear()
        engine._ao_mask_key = staticmethod(
            lambda effect: original_key(effect) + (effect.as_pointer(),))
        separate = render_pixels(Path(folder) / 'separate.png')
        assert calls == ['AO', 'AO'], calls
        assert np.max(np.abs(shared - separate)) <= 1.0 / 255.0, (
            np.max(np.abs(shared - separate)))
        engine._ao_mask_key = staticmethod(original_key)
        calls.clear()
        second.ao_radius *= 1.5
        render_pixels(Path(folder) / 'different.png')
        assert calls == ['AO', 'AO'], calls
        third = world.toon_effects.add()
        third.effect_type = 'AO'
        third.ao_color = (0.0, 0.0, 0.1)
        calls.clear()
        shared = render_pixels(Path(folder) / 'ao_aba_shared.png')
        assert calls == ['AO', 'AO'], calls
        calls.clear()
        engine._ao_mask_key = staticmethod(
            lambda effect: original_key(effect) + (effect.as_pointer(),))
        separate = render_pixels(Path(folder) / 'ao_aba_separate.png')
        assert calls == ['AO', 'AO', 'AO'], calls
        assert np.max(np.abs(shared - separate)) <= 1.0 / 255.0
        engine._ao_mask_key = staticmethod(original_key)

        material = bpy.data.materials.new('Emissive Test')
        tree = bpy.data.node_groups.new('Emissive Test', 'ToonRenderNodeTree')
        material.toon_tree = tree
        surface = tree.nodes.new('ToonSurfaceNode')
        output = tree.nodes.new('ToonMaterialOutputNode')
        tree.links.new(surface.outputs['Shader'], output.inputs['Surface'])
        surface.inputs['Emissive'].default_value = (2.0, 0.6, 0.2, 1.0)
        cube = bpy.data.objects['Cube']
        cube.data.materials.clear()
        cube.data.materials.append(material)
        world.toon_effects.clear()
        first_bloom = world.toon_effects.add()
        first_bloom.effect_type = 'BLOOM'
        second_bloom = world.toon_effects.add()
        second_bloom.effect_type = 'BLOOM'
        second_bloom.bloom_strength = 0.5
        original_bloom_key = engine._bloom_key
        original_prepare = engine._prepare_bloom_mips
        bloom_calls = []

        def counted_prepare(self, *args, **kwargs):
            bloom_calls.append(True)
            return original_prepare(self, *args, **kwargs)

        engine._prepare_bloom_mips = counted_prepare
        shared = render_pixels(Path(folder) / 'bloom_shared.png')
        assert len(bloom_calls) == 1, len(bloom_calls)
        bloom_calls.clear()
        engine._bloom_key = staticmethod(
            lambda effect: original_bloom_key(effect) + (effect.as_pointer(),))
        separate = render_pixels(Path(folder) / 'bloom_separate.png')
        assert len(bloom_calls) == 2, len(bloom_calls)
        assert np.max(np.abs(shared - separate)) <= 1.0 / 255.0, (
            np.max(np.abs(shared - separate)))
        engine._bloom_key = staticmethod(original_bloom_key)
        second_bloom.bloom_threshold *= 2.0
        third_bloom = world.toon_effects.add()
        third_bloom.effect_type = 'BLOOM'
        third_bloom.bloom_strength = 0.25
        bloom_calls.clear()
        shared = render_pixels(Path(folder) / 'bloom_aba_shared.png')
        assert len(bloom_calls) == 2, len(bloom_calls)
        bloom_calls.clear()
        engine._bloom_key = staticmethod(
            lambda effect: original_bloom_key(effect) + (effect.as_pointer(),))
        separate = render_pixels(Path(folder) / 'bloom_aba_separate.png')
        assert len(bloom_calls) == 3, len(bloom_calls)
        assert np.max(np.abs(shared - separate)) <= 1.0 / 255.0
        engine._bloom_key = staticmethod(original_bloom_key)
        world.toon_effects.clear()
        world.toon_effects.add().effect_type = 'AO'
        world.toon_effects.add().effect_type = 'TRANSMISSION'
        world.toon_effects.add().effect_type = 'TRANSMISSION'
        calls.clear()
        render_pixels(Path(folder) / 'transmission.png')
        assert calls == ['AO', 'TRANSMISSION', 'TRANSMISSION'], calls
finally:
    engine._ao_mask_key = staticmethod(original_key)
    engine._draw_contact_mask = original_mask
    if 'original_bloom_key' in globals():
        engine._bloom_key = staticmethod(original_bloom_key)
        engine._prepare_bloom_mips = original_prepare

print('TOON_POST_REUSE_OK', bpy.app.version_string)
