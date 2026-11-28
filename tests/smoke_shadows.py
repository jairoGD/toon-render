"""Check Point atlas orientation, shadow culling and opaque/alpha layers."""

from pathlib import Path
import sys
import tempfile

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render
from toon_render import shadows

toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
scene.view_settings.view_transform = 'Standard'
scene.render.resolution_x = 32
scene.render.resolution_y = 32
scene.render.resolution_percentage = 100
scene.toon_render_effects = False
light = bpy.data.objects['Light']
light.data.type = 'POINT'
light.location = (0.0, -2.0, 2.0)
light.data.toon_shadow_enabled = True
light.data.toon_shadow_resolution = '256'
light.data.toon_shadow_distance = 20.0
cube = bpy.data.objects['Cube']
far = cube.copy()
far.data = cube.data.copy()
scene.collection.objects.link(far)
far.location = (1000.0, 0.0, 0.0)

# The -Y face must project positive X to the right, as the fragment shader does.
clip = shadows._point_face_matrix(Vector((0.0, 0.0, 0.0)), 3, 20.0) @ Vector(
    (0.3, -1.0, 0.0, 1.0))
assert clip.x / clip.w > 0.0
assert 'face_uv = vec2(direction.x,' in toon_render._FRAGMENT_SHADER
planes = shadows._frustum_planes(shadows._point_face_matrix(
    Vector((0.0, 0.0, 0.0)), 0, 20.0))
assert shadows._sphere_in_frustum(Vector((2.0, 0.0, 0.0)), 0.1, planes)
assert not shadows._sphere_in_frustum(Vector((-2.0, 0.0, 0.0)), 0.1, planes)

original = shadows._get_shadow_shader
calls = []


def counted_shader(engine, graph, peeled):
    calls.append(peeled)
    return original(engine, graph, peeled)


shadows._get_shadow_shader = counted_shader
try:
    with tempfile.TemporaryDirectory() as folder:
        scene.render.filepath = str(Path(folder) / 'point.png')
        far.hide_render = True
        bpy.ops.render.render(write_still=True)
        near_count = len(calls)
        assert near_count > 0 and not any(calls), calls
        calls.clear()
        far.hide_render = False
        bpy.ops.render.render(write_still=True)
        assert len(calls) == near_count and not any(calls), calls

        material = bpy.data.materials.new('Transparent Caster')
        tree = bpy.data.node_groups.new('Transparent Caster', 'ToonRenderNodeTree')
        material.toon_tree = tree
        surface = tree.nodes.new('ToonSurfaceNode')
        output = tree.nodes.new('ToonMaterialOutputNode')
        tree.links.new(surface.outputs['Shader'], output.inputs['Surface'])
        surface.inputs['Alpha'].default_value = 0.5
        cube.data.materials.clear()
        cube.data.materials.append(material)
        calls.clear()
        bpy.ops.render.render(write_still=True)
        assert True in calls, calls
        surface.transparency_method = 'CUTOUT'
        surface.cutout_threshold = 0.4
        calls.clear()
        bpy.ops.render.render(write_still=True)
        assert calls and not any(calls), calls
        cube.data.materials.clear()
        for light_type in ('SPOT', 'SUN'):
            light.data.type = light_type
            if light_type == 'SPOT':
                light.rotation_euler = (-light.location).to_track_quat('-Z', 'Y').to_euler()
                light.data.spot_size = 1.5
            calls.clear()
            bpy.ops.render.render(write_still=True)
            assert calls and not any(calls), (light_type, calls)
finally:
    shadows._get_shadow_shader = original

print('TOON_SHADOWS_OK', bpy.app.version_string)
