"""Check that a shape key reuses static GPU data while updating positions."""

from pathlib import Path
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
scene.render.resolution_x = 32
scene.render.resolution_y = 32
scene.toon_viewport_shadows = False

mesh = bpy.data.meshes.new('Deforming Quad')
mesh.from_pydata(((-0.8, -0.2, 0), (-0.4, -0.2, 0),
                  (-0.4, 0.2, 0), (-0.8, 0.2, 0)), (), ((0, 1, 2, 3),))
mesh.update()
obj = bpy.data.objects.new('Deforming Quad', mesh)
scene.collection.objects.link(obj)
obj.shape_key_add(name='Basis')
moving = obj.shape_key_add(name='Move')
for point in moving.data:
    point.co.x += 1.2
bpy.context.view_layer.update()

rig_data = bpy.data.armatures.new('Deformation Rig')
rig = bpy.data.objects.new('Deformation Rig', rig_data)
scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
bone = rig_data.edit_bones.new('Move Bone')
bone.head = (0, 0, -0.5)
bone.tail = (0, 0, 0.5)
bpy.ops.object.mode_set(mode='OBJECT')

rigged_mesh = bpy.data.meshes.new('Rigged Quad')
rigged_mesh.from_pydata(((-0.8, -0.2, 0), (-0.4, -0.2, 0),
                         (-0.4, 0.2, 0), (-0.8, 0.2, 0)), (), ((0, 1, 2, 3),))
rigged_mesh.update()
rigged = bpy.data.objects.new('Rigged Quad', rigged_mesh)
scene.collection.objects.link(rigged)
rigged.vertex_groups.new(name='Move Bone').add((0, 1, 2, 3), 1.0, 'REPLACE')
rigged.modifiers.new('Mirror Before Armature', 'MIRROR')
rigged.modifiers.new('Armature', 'ARMATURE').object = rig
bpy.context.view_layer.update()

original_render = toon_render.ToonRenderEngine.render


def check_cache(self, depsgraph):
    import gpu

    shader = gpu.shader.from_builtin('UNIFORM_COLOR')
    target = gpu.types.GPUOffScreen(64, 64, format='RGBA16F')
    key = obj.as_pointer()
    try:
        samples = []
        static_buffers = []
        index_buffers = []
        for value in (0.0, 1.0):
            moving.value = value
            bpy.context.view_layer.update()
            current = bpy.context.evaluated_depsgraph_get()
            if value:
                self._viewport_batch_frames.pop(key, None)
            evaluated = obj.evaluated_get(current)
            assert toon_render._mesh_for_batch(evaluated, True) == (
                evaluated.data, False)
            self._collect_scene_items(current, Matrix.Identity(4),
                                      self._viewport_batches)
            cached = self._viewport_batches[key]
            assert cached[2] is not None
            batch = cached[1][0][1]
            static_buffers.append(cached[2][0])
            index_buffers.append(cached[2][2][0][1])
            with target.bind():
                gpu.state.viewport_set(0, 0, 64, 64)
                gpu.state.active_framebuffer_get().clear(color=(0, 0, 0, 1), depth=1)
                gpu.state.depth_test_set('NONE')
                gpu.state.blend_set('NONE')
                gpu.matrix.push()
                gpu.matrix.push_projection()
                try:
                    gpu.matrix.load_matrix(Matrix.Identity(4))
                    gpu.matrix.load_projection_matrix(Matrix.Identity(4))
                    shader.bind()
                    shader.uniform_float('color', (1, 0, 0, 1))
                    batch.draw(shader)
                finally:
                    gpu.matrix.pop_projection()
                    gpu.matrix.pop()
                framebuffer = gpu.state.active_framebuffer_get()
                left = tuple(framebuffer.read_color(13, 32, 1, 1, 4, 0, 'FLOAT')[0][0])
                right = tuple(framebuffer.read_color(52, 32, 1, 1, 4, 0, 'FLOAT')[0][0])
                samples.append((left, right))
        assert static_buffers[0] is static_buffers[1], 'Static UV buffer rebuilt'
        assert index_buffers[0] is index_buffers[1], 'Index buffer rebuilt'
        assert samples[0][0][0] > 0.5 and samples[0][1][0] < 0.1, samples
        assert samples[1][1][0] > 0.5 and samples[1][0][0] < 0.1, samples
        rigged_key = rigged.as_pointer()
        retained = []
        centers = []
        for offset in (0.0, 1.2):
            rig.pose.bones['Move Bone'].location.x = offset
            bpy.context.view_layer.update()
            current = bpy.context.evaluated_depsgraph_get()
            evaluated = rigged.evaluated_get(current)
            assert toon_render._mesh_for_batch(evaluated, True) == (
                evaluated.data, False)
            self._viewport_batch_frames.pop(rigged_key, None)
            self._collect_scene_items(current, Matrix.Identity(4),
                                      self._viewport_batches)
            state = self._viewport_batches[rigged_key][2]
            assert state is not None, 'Mirror before Armature used the fallback'
            retained.append((state[0], state[2][0][1]))
            evaluated_mesh = evaluated.to_mesh()
            try:
                centers.append(sum(vertex.co.x for vertex in evaluated_mesh.vertices)
                               / len(evaluated_mesh.vertices))
            finally:
                evaluated.to_mesh_clear()
        assert retained[0][0] is retained[1][0]
        assert retained[0][1] is retained[1][1]
        assert centers[1] > centers[0] + 1.0, centers
        rigged.modifiers['Mirror Before Armature'].use_axis[1] = True
        bpy.context.view_layer.update()
        current = bpy.context.evaluated_depsgraph_get()
        self._collect_scene_items(current, Matrix.Identity(4),
                                  self._viewport_batches)
        assert self._viewport_batches[rigged_key][2][0] is not retained[1][0], (
            'Changing Mirror topology kept the old static buffer')
        print('DEFORMATION_CACHE_OK', bpy.app.version_string, samples, centers,
              flush=True)
    finally:
        target.free()
    original_render(self, depsgraph)


toon_render.ToonRenderEngine.render = check_cache
bpy.ops.render.render()
