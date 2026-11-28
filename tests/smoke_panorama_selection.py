"""Check inverse panorama projection and panoramic object picking."""

from pathlib import Path
import math
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
camera = scene.camera
camera.location = (0, 0, 0)
camera.rotation_euler = (0, 0, 0)
camera.data.type = 'PANO'
cube = bpy.data.objects['Cube']
cube.location = (0, 0, -4)
bpy.context.view_layer.update()
area = next(area for area in bpy.context.screen.areas if area.type == 'VIEW_3D')
region = next(region for region in area.regions if region.type == 'WINDOW')
area.spaces.active.region_3d.view_perspective = 'CAMERA'
with bpy.context.temp_override(area=area, region=region):
    area.spaces.active.shading.type = 'SOLID'
    assert not toon_render.TOON_OT_select_panorama_object.poll(bpy.context)
    area.spaces.active.shading.type = 'RENDERED'
    assert toon_render.TOON_OT_select_panorama_object.poll(bpy.context)
    area.spaces.active.shading.type = 'MATERIAL'
    assert toon_render.TOON_OT_select_panorama_object.poll(bpy.context)
    area.spaces.active.shading.type = 'RENDERED'
rect = (0, 0, 800, 400)

for mode in ('EQUIRECTANGULAR', 'FISHEYE_EQUISOLID'):
    camera.data.panorama_type = mode
    for vector in ((0, 0, -1), (0.3, 0.2, -1), (-0.4, -0.1, -1)):
        point = toon_render.panorama.project_point(
            vector, camera.data, rect)
        assert point is not None, (mode, vector)
        direction = toon_render.panorama.unproject_direction(
            *point, camera.data, rect)
        assert direction is not None
        assert sum((a - b / math.sqrt(sum(c*c for c in vector))) ** 2
                   for a, b in zip(direction, vector)) < 1e-9

    with bpy.context.temp_override(area=area, region=region):
        frame = toon_render._panorama_camera_frame(bpy.context, camera)
        assert frame is not None
        frame_x, frame_y, frame_width, frame_height = frame
        border = (frame_x + frame_width / 2, frame_y)
        cube.select_set(False)
        camera.select_set(False)
        assert toon_render.TOON_OT_select_panorama_object.select_at(
            bpy.context, *border)
        assert camera.select_get(), (mode, border, frame)
        camera.select_set(False)
        projected = toon_render.panorama.project_point(
            camera.matrix_world.inverted() @ cube.location,
            camera.data, frame)
        assert projected is not None
        cube.select_set(False)
        assert toon_render.TOON_OT_select_panorama_object.select_at(
            bpy.context, *projected)
        assert cube.select_get(), mode
        assert toon_render.TOON_OT_select_panorama_object.select_at(
            bpy.context, *projected, extend=True)
        assert not cube.select_get(), mode
        assert hasattr(area.spaces.active.overlay, 'show_outline_selected')

bpy.ops.object.armature_add(enter_editmode=True, location=(0, 0, -3))
armature = bpy.context.object
bone = armature.data.edit_bones[0]
bone.head = (2, 0, 0)
bone.tail = (4, 1, 0)
bpy.ops.object.mode_set(mode='OBJECT')
bpy.context.view_layer.update()
if bpy.app.version < (5, 0, 0):
    toon_render._sync_bone_overlay(area.spaces.active, True)
    toon_render._sync_legacy_view(area.spaces.active, True)
    assert not area.spaces.active.overlay.show_overlays
for mode in ('EQUIRECTANGULAR', 'FISHEYE_EQUISOLID'):
    camera.data.panorama_type = mode
    with bpy.context.temp_override(area=area, region=region):
        frame = toon_render._panorama_camera_frame(bpy.context, camera)
        pixel = toon_render.panorama.project_point(
            camera.matrix_world.inverted() @ (
                armature.matrix_world @ armature.pose.bones[0].head.lerp(
                    armature.pose.bones[0].tail, 0.5)), camera.data, frame)
        assert pixel is not None
        armature.select_set(False)
        assert toon_render.TOON_OT_select_panorama_object.select_at(
            bpy.context, *pixel)
        assert armature.select_get(), mode
        assert toon_render.TOON_OT_select_panorama_object.select_at(
            bpy.context, *pixel, extend=True)
        assert not armature.select_get(), mode
        if bpy.app.version < (5, 0, 0):
            toon_render._sync_bone_overlay(area.spaces.active, False)
        area.spaces.active.overlay.show_bones = False
        assert toon_render.TOON_OT_select_panorama_object.select_at(
            bpy.context, *pixel)
        assert not armature.select_get(), mode
        area.spaces.active.overlay.show_bones = True
        if bpy.app.version < (5, 0, 0):
            toon_render._sync_bone_overlay(area.spaces.active, True)
if bpy.app.version < (5, 0, 0):
    with bpy.context.temp_override(area=area, region=region):
        area.spaces.active.shading.type = 'MATERIAL'
        toon_render._sync_legacy_view(area.spaces.active, True)
        assert toon_render._panorama_header_active(bpy.context)
        assert toon_render._panorama_custom_overlays_enabled(area.spaces.active)
        assert not area.spaces.active.overlay.show_overlays
        toon_render.TOON_OT_toggle_panorama_overlays.execute(None, bpy.context)
        assert not toon_render._panorama_custom_overlays_enabled(area.spaces.active)
        toon_render.TOON_OT_toggle_panorama_overlays.execute(None, bpy.context)
        assert toon_render._panorama_custom_overlays_enabled(area.spaces.active)
        assert not area.spaces.active.overlay.show_overlays
    toon_render._sync_bone_overlay(area.spaces.active, False)
    toon_render._sync_legacy_view(area.spaces.active, False)
armature.select_set(True)
bpy.context.view_layer.objects.active = armature
bpy.ops.object.mode_set(mode='POSE')
with bpy.context.temp_override(area=area, region=region):
    area.spaces.active.shading.type = 'MATERIAL'
    assert toon_render.TOON_OT_select_panorama_bone.poll(bpy.context)
    area.spaces.active.shading.type = 'SOLID'
    assert not toon_render.TOON_OT_select_panorama_bone.poll(bpy.context)
bpy.ops.object.mode_set(mode='OBJECT')

assert any(item.idname == toon_render.TOON_OT_select_panorama_object.bl_idname
           and item.type == 'RIGHTMOUSE'
           for _keymap, item in toon_render._PANORAMA_BONE_KEYMAPS)
assert any(item.idname == toon_render.TOON_OT_select_panorama_bone.bl_idname
           and item.type == 'RIGHTMOUSE'
           for _keymap, item in toon_render._PANORAMA_BONE_KEYMAPS)
original_keymap = bpy.context.preferences.keymap.active_keyconfig
try:
    bpy.context.preferences.keymap.active_keyconfig = 'Blender 27x'
    assert toon_render._selection_mouse_button(bpy.context) == 'RIGHTMOUSE'
finally:
    bpy.context.preferences.keymap.active_keyconfig = original_keymap
if bpy.app.version < (5, 0, 0):
    from bl_ui import space_view3d
    original_draw = toon_render._ORIGINAL_VIEW3D_HEADER_DRAW
    assert original_draw is not None
    assert space_view3d.VIEW3D_HT_header.draw._draw_funcs[0] is not original_draw
toon_render.unregister()
if bpy.app.version < (5, 0, 0):
    assert space_view3d.VIEW3D_HT_header.draw._draw_funcs[0] is original_draw
print('TOON_PANORAMA_SELECTION_OK', bpy.app.version_string)
