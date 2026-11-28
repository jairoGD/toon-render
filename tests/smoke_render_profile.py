"""Profile F12 stages at a representative image size."""

from pathlib import Path
from time import perf_counter
import os
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
scene.render.resolution_x = int(os.environ.get('TOON_PROFILE_WIDTH', '1280'))
scene.render.resolution_y = int(os.environ.get('TOON_PROFILE_HEIGHT', '720'))
scene.render.resolution_percentage = 100
scene.camera.data.type = 'PANO' if os.environ.get('TOON_PROFILE_PANO') else 'PERSP'
if scene.camera.data.type == 'PANO':
    scene.camera.location = (0, 0, 0)
    scene.camera.rotation_euler = (0, 0, 0)
    scene.camera.data.panorama_type = 'FISHEYE_EQUISOLID'
    bpy.data.objects['Cube'].location = (0, 0, -3)
material = toon_render.toon_nodes.create_material(bpy.data.objects['Cube'])
material.toon_unlit = True
if os.environ.get('TOON_PROFILE_EFFECTS'):
    effect = scene.world.toon_effects.add()
    effect.effect_type = 'OUTLINE'
    bpy.data.objects['Light'].data.toon_shadow_enabled = True

profile = {'pixels': 0.0, 'collect': 0.0, 'shadow_scene': 0.0,
           'effects': 0.0, 'stitch': 0.0}


def timed_method(name):
    original = getattr(toon_render.ToonRenderEngine, name)

    def wrapped(self, *args, **kwargs):
        start = perf_counter()
        try:
            return original(self, *args, **kwargs)
        finally:
            profile[name] = profile.get(name, 0.0) + perf_counter() - start

    setattr(toon_render.ToonRenderEngine, name, wrapped)


for method in ('_render_camera_pixels', '_collect_scene_items',
               '_draw_scene_shadows', '_draw_with_effects'):
    timed_method(method)

original_stitch = toon_render.panorama.stitch_panorama


def timed_stitch(*args, **kwargs):
    start = perf_counter()
    try:
        return original_stitch(*args, **kwargs)
    finally:
        profile['stitch'] += perf_counter() - start


toon_render.panorama.stitch_panorama = timed_stitch
start = perf_counter()
bpy.ops.render.render()
elapsed = perf_counter() - start
print('TOON_RENDER_PROFILE', bpy.app.version_string,
      scene.render.resolution_x, scene.render.resolution_y,
      'PANO' if scene.camera.data.type == 'PANO' else 'PERSP',
      'EFFECTS' if os.environ.get('TOON_PROFILE_EFFECTS') else 'PLAIN',
      'TOTAL', round(elapsed, 3),
      {name: round(seconds, 3) for name, seconds in profile.items()}, flush=True)
