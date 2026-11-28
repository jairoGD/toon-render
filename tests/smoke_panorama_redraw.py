"""Count Blender 4.x redraws caused by temporary panorama overlay state."""

from pathlib import Path
import os
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

if os.environ.get('TOON_OLD_OVERLAY_SETTER'):
    sync_view = toon_render._sync_legacy_view

    def repeated_setter(space, active):
        sync_view(space, active)
        if active:
            space.overlay.show_overlays = False
            space.show_gizmo = False

    toon_render._sync_legacy_view = repeated_setter

draw_count = 0
original_draw = toon_render.ToonRenderEngine.view_draw


def counted_draw(self, context, depsgraph):
    global draw_count
    draw_count += 1
    original_draw(self, context, depsgraph)


toon_render.ToonRenderEngine.view_draw = counted_draw
bpy.context.preferences.view.show_splash = False
toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
scene.camera.location = (0, 0, 0)
scene.camera.rotation_euler = (0, 0, 0)
scene.camera.data.type = 'PANO'
scene.camera.data.panorama_type = 'FISHEYE_EQUISOLID'
area = next(area for area in bpy.context.screen.areas if area.type == 'VIEW_3D')
area.spaces.active.region_3d.view_perspective = 'CAMERA'
area.spaces.active.shading.type = os.environ.get('TOON_SHADING', 'RENDERED')


def finish():
    print('TOON_PANORAMA_REDRAW_COUNT', draw_count,
          'old' if os.environ.get('TOON_OLD_OVERLAY_SETTER') else 'fixed',
          area.spaces.active.shading.type,
          area.spaces.active.overlay.show_overlays,
          area.spaces.active.show_gizmo, flush=True)
    bpy.ops.wm.quit_blender()
    return None


bpy.app.timers.register(finish, first_interval=4.0)
