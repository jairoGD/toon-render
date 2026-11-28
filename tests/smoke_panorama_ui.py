"""Exercise object mouse selection and Toon node menus in a real Blender window."""

from pathlib import Path
import os
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

bpy.context.preferences.view.show_splash = False
toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
camera = scene.camera
camera.location = (0, 0, 0)
camera.rotation_euler = (0, 0, 0)
camera.data.type = 'PANO'
camera.data.panorama_type = 'FISHEYE_EQUISOLID'
camera.data.toon_panorama_viewport_quality = 0.5
cube = bpy.data.objects['Cube']
cube.location = (0, 0, -3)
bpy.context.view_layer.update()
toon_render.toon_nodes.create_material(cube)
area = next(area for area in bpy.context.screen.areas if area.type == 'VIEW_3D')
area.spaces.active.region_3d.view_perspective = 'CAMERA'
area.spaces.active.shading.type = os.environ.get('TOON_SHADING', 'RENDERED')


def click_object():
    region = next(region for region in area.regions if region.type == 'WINDOW')
    with bpy.context.temp_override(area=area, region=region):
        frame = toon_render._panorama_camera_frame(bpy.context, camera)
        pixel = toon_render.panorama.project_point(
            camera.matrix_world.inverted() @ cube.matrix_world.translation,
            camera.data, frame)
    assert pixel is not None
    cube.select_set(False)
    x, y = round(region.x + pixel[0]), round(region.y + pixel[1])
    window = bpy.context.window
    window.event_simulate('MOUSEMOVE', 'NOTHING', x=x, y=y)
    window.event_simulate('LEFTMOUSE', 'PRESS', x=x, y=y)
    window.event_simulate('LEFTMOUSE', 'RELEASE', x=x, y=y)
    bpy.app.timers.register(check_click, first_interval=0.6)
    return None


def check_click():
    assert cube.select_get(), 'Panoramic object mouse click missed the cube'
    print('TOON_PANORAMA_UI_OBJECT_CLICK_OK', flush=True)
    bpy.context.preferences.keymap.active_keyconfig = 'Blender 27x'
    bpy.app.timers.register(click_right, first_interval=0.8)
    return None


def click_right():
    assert toon_render._selection_mouse_button(bpy.context) == 'RIGHTMOUSE'
    print('TOON_PANORAMA_KEYMAP',
          bpy.context.preferences.keymap.active_keyconfig,
          bpy.context.window_manager.keyconfigs.active.name, flush=True)
    region = next(region for region in area.regions if region.type == 'WINDOW')
    with bpy.context.temp_override(area=area, region=region):
        frame = toon_render._panorama_camera_frame(bpy.context, camera)
        pixel = toon_render.panorama.project_point(
            camera.matrix_world.inverted() @ cube.matrix_world.translation,
            camera.data, frame)
    cube.select_set(False)
    x, y = round(region.x + pixel[0]), round(region.y + pixel[1])
    bpy.context.window.event_simulate('MOUSEMOVE', 'NOTHING', x=x, y=y)
    bpy.context.window.event_simulate('RIGHTMOUSE', 'PRESS', x=x, y=y)
    bpy.context.window.event_simulate('RIGHTMOUSE', 'RELEASE', x=x, y=y)
    bpy.app.timers.register(check_right, first_interval=0.6)
    return None


def check_right():
    assert cube.select_get(), 'Blender 2.7x right mouse selection missed the cube'
    print('TOON_PANORAMA_UI_RIGHT_CLICK_OK', flush=True)
    area.ui_type = toon_render.toon_nodes.ToonNodeTree.bl_idname
    region = next(region for region in area.regions if region.type == 'WINDOW')
    with bpy.context.temp_override(area=area, region=region):
        bpy.ops.wm.call_menu(name='TOON_MT_add_color')
    bpy.app.timers.register(capture_menu, first_interval=0.6)
    return None


def capture_menu():
    path = Path(__file__).with_name('smoke_panorama_menu.png')
    bpy.ops.screen.screenshot(filepath=str(path))
    print('TOON_PANORAMA_UI_MENU_OK', path, flush=True)
    bpy.ops.wm.quit_blender()
    return None


bpy.app.timers.register(click_object, first_interval=5.0)
