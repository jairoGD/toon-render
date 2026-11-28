"""Check object and pose-bone transforms as Mapping texture controllers."""

from pathlib import Path
import math
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
scene.view_settings.view_transform = 'Standard'
scene.render.resolution_x = scene.render.resolution_y = 65
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.camera.data.type = 'ORTHO'
scene.camera.data.ortho_scale = 4.0
scene.camera.location = (0.0, 0.0, 5.0)
scene.camera.rotation_euler = (0.0, 0.0, 0.0)
cube = bpy.data.objects['Cube']
material = toon_render.toon_nodes.create_material(cube)
material.toon_unlit = True
tree = material.toon_tree
surface = next(node for node in tree.nodes if node.bl_idname == 'ToonSurfaceNode')
image = bpy.data.images.new('Controller Test', width=2, height=1, alpha=True)
image.pixels[:] = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0, 1.0, 1.0)
image.update()
texture = tree.nodes.new('ToonImageTextureNode')
texture.image = image
mapping = tree.nodes.new('ToonMappingNode')
mapping.mapping_type = 'OBJECT_TRANSFORM'
tree.links.new(mapping.outputs['Vector'], texture.inputs['Vector'])
tree.links.new(texture.outputs['Color'], surface.inputs['Color'])
controller = bpy.data.objects.new('Texture Controller', None)
scene.collection.objects.link(controller)
mapping.mapping_object = controller


def render_case(label):
    path = Path(__file__).with_name('smoke_object_transform_' + label + '.png')
    scene.render.filepath = str(path)
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    result = bpy.data.images.load(str(path), check_existing=False)
    index = (32 * 65 + 32) * 4
    pixel = tuple(result.pixels[index:index + 4])
    bpy.data.images.remove(result)
    path.unlink()
    print(label, pixel)
    return pixel


def expect(pixel, channel):
    assert pixel[channel] > 0.8 and pixel[2 - channel] < 0.2, pixel


def expect_center(pixel):
    assert (0.6 < pixel[0] < 0.85 and 0.6 < pixel[2] < 0.85
            and abs(pixel[0] - pixel[2]) < 0.1), pixel


expect_center(render_case('object_origin'))
mapping.mapping_rotation[2] = math.pi / 2
mapping.mapping_scale = (2.0, 2.0, 1.0)
expect_center(render_case('center_rotated_scaled'))
mapping.mapping_rotation = (0.0, 0.0, 0.0)
mapping.mapping_scale = (1.0, 1.0, 1.0)
mapping.mapping_location = (0.1, 0.0, 0.0)
offset = render_case('center_offset')
mapping.mapping_rotation[2] = math.pi / 2
mapping.mapping_scale = (2.0, 2.0, 1.0)
offset_rotated = render_case('center_offset_rotated_scaled')
assert max(abs(a - b) for a, b in zip(offset, offset_rotated)) < 0.03
mapping.mapping_location = (0.0, 0.0, 0.0)
mapping.mapping_rotation = (0.0, 0.0, 0.0)
mapping.mapping_scale = (1.0, 1.0, 1.0)
controller.location.x = 0.25
expect(render_case('object_shifted_red'), 0)
controller.location.x = -0.25
expect(render_case('object_shifted_blue'), 2)
controller.location.x = 0.25
controller.keyframe_insert(data_path='location', frame=1)
controller.location.x = -0.25
controller.keyframe_insert(data_path='location', frame=2)
scene.frame_set(1)
expect(render_case('animated_frame_1'), 0)
scene.frame_set(2)
expect(render_case('animated_frame_2'), 2)

# The matrix sent to the shader includes the controller's position, rotation,
# and scale, and uses the evaluated pose for a bone controller.
controller.rotation_euler.z = math.radians(30)
controller.scale = (2.0, 0.5, 1.0)
graph = toon_render.toon_graph.compile_material(
    material, next(node for node in tree.nodes
                   if node.bl_idname == 'ToonMaterialOutputNode'), surface)
uniform = next(iter(graph.object_transforms))


class UniformProbe:
    def __init__(self):
        self.values = {}

    def uniform_float(self, name, value):
        self.values[name] = value

    def uniform_sampler(self, name, value):
        pass


probe = UniformProbe()
graph.bind(probe, lambda kind, source: None, bpy.context.evaluated_depsgraph_get())
expected = controller.matrix_world.inverted_safe()
assert max(abs(probe.values[uniform][row][col] - expected[row][col])
           for row in range(4) for col in range(4)) < 1e-5

armature_data = bpy.data.armatures.new('Texture Rig')
armature = bpy.data.objects.new('Texture Rig', armature_data)
scene.collection.objects.link(armature)
bpy.context.view_layer.objects.active = armature
armature.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
bone = armature_data.edit_bones.new('Texture Bone')
bone.head = (0.0, 0.0, 0.0)
bone.tail = (0.0, 0.0, 1.0)
bpy.ops.object.mode_set(mode='OBJECT')
mapping.mapping_object = armature
mapping.mapping_bone = 'Texture Bone'
armature.location.x = -0.25
pose = armature.pose.bones['Texture Bone']
pose.location.z = 0.2
bpy.context.view_layer.update()
graph = toon_render.toon_graph.compile_material(
    material, next(node for node in tree.nodes
                   if node.bl_idname == 'ToonMaterialOutputNode'), surface)
uniform = next(iter(graph.object_transforms))
probe = UniformProbe()
depsgraph = bpy.context.evaluated_depsgraph_get()
graph.bind(probe, lambda kind, source: None, depsgraph)
evaluated = armature.evaluated_get(depsgraph)
expected = (evaluated.matrix_world @ evaluated.pose.bones['Texture Bone'].matrix).inverted_safe()
assert max(abs(probe.values[uniform][row][col] - expected[row][col])
           for row in range(4) for col in range(4)) < 1e-5
expect(render_case('bone_controller'), 2)
for plane in ('XZ', 'YZ'):
    mapping.projection_axis = plane
    assert render_case('bone_' + plane.lower())[3] > 0.9
print('TOON_OBJECT_TRANSFORM_MAPPING_OK', bpy.app.version_string)
