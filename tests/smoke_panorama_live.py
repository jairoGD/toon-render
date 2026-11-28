"""Open a rendered camera viewport, capture a screenshot, then exit Blender."""

from pathlib import Path
import importlib
import os
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

# Reproduce Blender retaining a pre-update panorama module in memory.
del toon_render.panorama.COMPOSITE_FRAGMENT_SHADER
toon_render = importlib.reload(toon_render)
assert toon_render.panorama.COMPOSITE_FRAGMENT_SHADER

bpy.context.preferences.view.show_splash = False
toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
scene.view_settings.view_transform = 'Standard'
scene.camera.location = (0, 0, 0)
scene.camera.rotation_euler = (0, 0, 0)
scene.camera.data.type = 'PANO'
scene.camera.data.panorama_type = os.environ.get(
    'TOON_PANORAMA_MODE', 'FISHEYE_EQUISOLID')
scene.camera.data.toon_panorama_viewport_quality = 0.5
bpy.data.objects['Cube'].location = (0, 0, -3)
material = toon_render.toon_nodes.create_material(bpy.data.objects['Cube'])
material.toon_unlit = True
surface = next(node for node in material.toon_tree.nodes
               if node.bl_idname == 'ToonSurfaceNode')
surface.inputs['Color'].default_value = (1, 0, 0, 1)
if os.environ.get('TOON_PANORAMA_EFFECT'):
    effect = scene.world.toon_effects.add()
    effect.effect_type = 'MOSAIC'
if (os.environ.get('TOON_PANORAMA_BONES')
        or os.environ.get('TOON_PANORAMA_BONES_OBJECT')):
    bpy.ops.object.armature_add(enter_editmode=True, location=(0, 0, -3))
    armature = bpy.context.object
    bone = armature.data.edit_bones[0]
    bone.head = (2, 0, 0)
    bone.tail = (4, 1, 0)
    bpy.ops.object.mode_set(mode='OBJECT')
    if not os.environ.get('TOON_PANORAMA_BONES_OBJECT'):
        bpy.ops.object.mode_set(mode='POSE')

for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        area.spaces.active.region_3d.view_perspective = 'CAMERA'
        area.spaces.active.shading.type = os.environ.get('TOON_SHADING', 'RENDERED')


def capture():
    if os.environ.get('TOON_PANORAMA_CLICK_TEST'):
        if os.environ.get('TOON_PANORAMA_27X'):
            bpy.context.preferences.keymap.active_keyconfig = 'Blender 27x'
        area = next(area for area in bpy.context.screen.areas
                    if area.type == 'VIEW_3D')
        region = next(region for region in area.regions
                      if region.type == 'WINDOW')
        with bpy.context.temp_override(area=area, region=region):
            frame = toon_render._panorama_camera_frame(bpy.context, scene.camera)
            midpoint = toon_render.panorama.project_point(
                scene.camera.matrix_world.inverted() @
                (armature.matrix_world @ armature.pose.bones[0].head.lerp(
                    armature.pose.bones[0].tail, 0.5)),
                scene.camera.data, frame)
        object_bones = bool(os.environ.get('TOON_PANORAMA_BONES_OBJECT'))
        if object_bones:
            armature.select_set(False)
        else:
            toon_render._set_pose_bone_selected(armature.pose.bones[0], False)
        screen_x = round(region.x + midpoint[0])
        screen_y = round(region.y + midpoint[1])
        window = bpy.context.window
        window.event_simulate('MOUSEMOVE', 'NOTHING', x=screen_x, y=screen_y)
        button = toon_render._selection_mouse_button(bpy.context)
        window.event_simulate(button, 'PRESS', x=screen_x, y=screen_y)
        window.event_simulate(button, 'RELEASE', x=screen_x, y=screen_y)

        def verify_click():
            try:
                if object_bones:
                    assert armature.select_get()
                    print('TOON_PANORAMA_ARMATURE_MOUSE_PICK_OK', flush=True)
                else:
                    assert toon_render._pose_bone_selected(armature.pose.bones[0])
                    print('TOON_PANORAMA_MOUSE_PICK_OK', flush=True)
            finally:
                os.environ.pop('TOON_PANORAMA_CLICK_TEST', None)
                capture()
            return None

        bpy.app.timers.register(verify_click, first_interval=0.7)
        return None

    path = Path(__file__).with_name('smoke_panorama_live.png')
    try:
        if os.environ.get('TOON_PANORAMA_BONES_OBJECT'):
            area = next(area for area in bpy.context.screen.areas
                        if area.type == 'VIEW_3D')
            region = next(region for region in area.regions
                          if region.type == 'WINDOW')
            with bpy.context.temp_override(area=area, region=region):
                frame = toon_render._panorama_camera_frame(bpy.context, scene.camera)
                segments = list(toon_render._project_pose_bones(
                    bpy.context, scene.camera, frame))
            assert segments and segments[0][0] == armature
            assert bpy.context.mode == 'OBJECT'
            assert not area.spaces.active.overlay.show_bones
            assert not area.spaces.active.overlay.show_extras
            assert not area.spaces.active.overlay.show_cursor
            if bpy.app.version < (5, 0, 0):
                assert not area.spaces.active.overlay.show_overlays
                assert not area.spaces.active.show_gizmo
            print('TOON_PANORAMA_OBJECT_BONES_OK', len(segments), flush=True)
        if os.environ.get('TOON_PANORAMA_BONES'):
            area = next(area for area in bpy.context.screen.areas
                        if area.type == 'VIEW_3D')
            region = next(region for region in area.regions
                          if region.type == 'WINDOW')
            with bpy.context.temp_override(area=area, region=region):
                frame = toon_render._panorama_camera_frame(bpy.context, scene.camera)
                midpoint = toon_render.panorama.project_point(
                    scene.camera.matrix_world.inverted() @
                    (armature.matrix_world @ armature.pose.bones[0].head.lerp(
                        armature.pose.bones[0].tail, 0.5)),
                    scene.camera.data, frame)
                assert midpoint is not None
                toon_render._set_pose_bone_selected(armature.pose.bones[0], False)
                assert toon_render.TOON_OT_select_panorama_bone.select_at(
                    bpy.context, *midpoint)
                assert toon_render._pose_bone_selected(armature.pose.bones[0])
                assert any(
                    item.idname == toon_render.TOON_OT_select_panorama_bone.bl_idname
                    for keymap, item in toon_render._PANORAMA_BONE_KEYMAPS)
                print('TOON_PANORAMA_BONE_PICK_OK', midpoint,
                      area.spaces.active.overlay.show_bones, flush=True)
        bpy.ops.screen.screenshot(filepath=str(path))
        print('TOON_PANORAMA_LIVE_SCREENSHOT', path, flush=True)
    finally:
        if (os.environ.get('TOON_PANORAMA_BONES')
                or os.environ.get('TOON_PANORAMA_BONES_OBJECT')):
            if os.environ.get('TOON_PANORAMA_SOLID_TEST'):
                area.spaces.active.shading.type = 'SOLID'
            else:
                area.spaces.active.region_3d.view_perspective = 'PERSP'
            area.tag_redraw()

            def verify_restore():
                print('TOON_PANORAMA_BONE_RESTORE_OK',
                      area.spaces.active.overlay.show_bones, flush=True)
                assert area.spaces.active.overlay.show_bones
                assert area.spaces.active.overlay.show_extras
                assert area.spaces.active.overlay.show_cursor
                if bpy.app.version < (5, 0, 0):
                    assert area.spaces.active.overlay.show_overlays
                    assert area.spaces.active.show_gizmo
                if os.environ.get('TOON_PANORAMA_SOLID_TEST'):
                    region = next(region for region in area.regions
                                  if region.type == 'WINDOW')
                    with bpy.context.temp_override(area=area, region=region):
                        picker = (toon_render.TOON_OT_select_panorama_bone
                                  if bpy.context.mode == 'POSE' else
                                  toon_render.TOON_OT_select_panorama_object)
                        assert not picker.poll(bpy.context)
                    if bpy.context.mode == 'OBJECT':
                        assert area.spaces.active.overlay.show_outline_selected
                    print('TOON_PANORAMA_SOLID_RESTORE_OK', flush=True)
                bpy.ops.wm.quit_blender()
                return None

            bpy.app.timers.register(verify_restore, first_interval=1.0)
        else:
            bpy.ops.wm.quit_blender()
    return None


bpy.app.timers.register(capture, first_interval=5.0)
