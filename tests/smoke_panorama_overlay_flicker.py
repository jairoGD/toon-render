"""Log panorama overlay state across repeated viewport redraws."""

from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

bpy.context.preferences.view.show_splash = False
original_watchdog = toon_render._bone_overlay_watchdog


def observed_watchdog():
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type != 'VIEW_3D':
                continue
            space = area.spaces.active
            print('OVERLAY_BEFORE', space.as_pointer(), window.scene.render.engine,
                  space.shading.type, space.region_3d.view_perspective,
                  window.view_layer.objects.active.mode if window.view_layer.objects.active else None,
                  space.overlay.show_overlays, space.show_gizmo,
                  space.overlay.show_bones, space.overlay.show_outline_selected,
                  space.overlay.show_extras, space.overlay.show_cursor,
                  list(toon_render._PANORAMA_BONE_STATES),
                  list(toon_render._PANORAMA_OUTLINE_STATES),
                  list(toon_render._PANORAMA_EXTRAS_STATES), flush=True)
    result = original_watchdog()
    print('OVERLAY_AFTER', result,
          list(toon_render._PANORAMA_BONE_STATES),
          list(toon_render._PANORAMA_OUTLINE_STATES), flush=True)
    return result


toon_render._bone_overlay_watchdog = observed_watchdog
toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
scene.camera.location = (0, 0, 0)
scene.camera.rotation_euler = (0, 0, 0)
scene.camera.data.type = 'PANO'
scene.camera.data.panorama_type = 'FISHEYE_EQUISOLID'
bpy.ops.object.armature_add(location=(2, 0, -3))
bpy.ops.object.select_all(action='DESELECT')
cube = bpy.data.objects['Cube']
cube.location = (2, 0, -3)
cube.select_set(True)
bpy.context.view_layer.objects.active = cube
area = next(area for area in bpy.context.screen.areas if area.type == 'VIEW_3D')
area.spaces.active.region_3d.view_perspective = 'CAMERA'
area.spaces.active.shading.type = 'RENDERED'


def finish():
    bpy.ops.screen.screenshot(
        filepath=str(Path(__file__).with_name('smoke_panorama_native_overlay.png')))
    bpy.ops.wm.quit_blender()
    return None


bpy.app.timers.register(finish, first_interval=4.0)
