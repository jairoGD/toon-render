"""Verify Bloom crosses panorama cube-face boundaries after stitching."""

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
scene.render.resolution_x = 256
scene.render.resolution_y = 128
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.toon_transparent = True
scene.camera.location = (0, 0, 0)
scene.camera.rotation_euler = (0, 0, 0)
scene.camera.data.type = 'PANO'
scene.camera.data.panorama_type = 'EQUIRECTANGULAR'
scene.camera.data.toon_panorama_quality = 1.0
bpy.data.objects['Cube'].hide_render = True
bpy.data.objects['Light'].hide_render = True
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16,
                                     radius=0.45, location=(3, 0, -3))
material = toon_render.toon_nodes.create_material(bpy.context.object)
material.toon_unlit = True
surface = next(node for node in material.toon_tree.nodes
               if node.bl_idname == 'ToonSurfaceNode')
surface.inputs['Color'].default_value = (0, 0, 0, 1)
surface.inputs['Emissive'].default_value = (1, 0.5, 0.1, 1)
effect = scene.world.toon_effects.add()
effect.effect_type = 'BLOOM'
effect.bloom_radius = 40
effect.bloom_strength = 2

with tempfile.TemporaryDirectory() as folder:
    def render(name):
        path = Path(folder) / (name + '.png')
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(str(path), check_existing=False)
        pixels = tuple(image.pixels)
        bpy.data.images.remove(image)
        return lambda x, y: pixels[(y * 256 + x) * 4:(y * 256 + x) * 4 + 4]

    effect.enabled = False
    baseline = render('baseline')
    effect.enabled = True
    panorama = render('equirect')
    left = panorama(147, 64)
    right = panorama(173, 64)
    assert left[0] > baseline(147, 64)[0] + 0.03, left
    assert right[0] > baseline(173, 64)[0] + 0.03, right
    assert left[3] > baseline(147, 64)[3]
    assert right[3] > baseline(173, 64)[3]

    scene.toon_panorama_compositing = 'CPU'
    cpu_panorama = render('cpu_fallback')
    assert abs(cpu_panorama(147, 64)[0] - left[0]) < 0.03

    scene.camera.data.panorama_type = 'FISHEYE_EQUISOLID'
    scene.camera.data.fisheye_lens = 10.5
    scene.camera.data.fisheye_fov = 3.14159265
    fisheye = render('fisheye')
    assert max(fisheye(128, 64)[:3]) >= 0.0
    print('TOON_PANORAMA_BLOOM_OK', bpy.app.version_string,
          tuple(round(v, 3) for v in left), tuple(round(v, 3) for v in right))

scene.camera.data.panorama_type = 'EQUIRECTANGULAR'
scene.toon_panorama_compositing = 'GPU'
scene.render.resolution_x = 512
scene.render.resolution_y = 256
scene.toon_transparent = False
scene.world.toon_background_color = (0.0, 0.0, 0.0)
scene.render.filepath = str(Path(__file__).with_name('panorama_bloom_preview.png'))
bpy.ops.render.render(write_still=True)
preview = bpy.data.images.load(scene.render.filepath, check_existing=False)
for x, y in ((0, 0), (256, 128), (320, 128), (400, 128)):
    print('PANORAMA_PREVIEW_SAMPLE', x, y,
          tuple(preview.pixels[(y * 512 + x) * 4:(y * 512 + x) * 4 + 4]))
bpy.data.images.remove(preview)
scene.camera.data.panorama_type = 'FISHEYE_EQUISOLID'
scene.render.resolution_y = 512
scene.render.filepath = str(Path(__file__).with_name('fisheye_bloom_preview.png'))
bpy.ops.render.render(write_still=True)
