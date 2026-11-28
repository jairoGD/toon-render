"""Check that panoramic viewport shares camera-independent shadow maps."""

from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render


toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
scene.toon_viewport_shadows = True
scene.camera.data.type = 'PANO'
scene.camera.data.panorama_type = 'EQUIRECTANGULAR'
scene.camera.location = (0, 0, 0)
scene.camera.rotation_euler = (0, 0, 0)

cube = bpy.data.objects['Cube']
cube.location = (0, 0, -3)
material = toon_render.toon_nodes.create_material(cube)
material.toon_unlit = True
back_cube = cube.copy()
back_cube.data = cube.data.copy()
scene.collection.objects.link(back_cube)
back_cube.location = (0, 0, 3)

point = bpy.data.objects['Light']
point.data.type = 'POINT'
point.data.toon_shadow_enabled = True
point.data.toon_shadow_resolution = '256'
point.location = (0, 0, -1)

spot_data = bpy.data.lights.new('Spot', 'SPOT')
spot_data.toon_shadow_enabled = True
spot_data.toon_shadow_resolution = '256'
spot = bpy.data.objects.new('Spot', spot_data)
scene.collection.objects.link(spot)
spot.location = (1, 0, -1)
spot.rotation_euler = (0, 0, 0)

point_matrices = toon_render.shadows._point_face_matrix
light_matrices = toon_render.shadows._light_matrix
counts = {'point': 0, 'spot': 0}


def count_point(*args):
    counts['point'] += 1
    return point_matrices(*args)


def count_light(*args):
    if args[0].data.type == 'SPOT':
        counts['spot'] += 1
    return light_matrices(*args)


toon_render.shadows._point_face_matrix = count_point
toon_render.shadows._light_matrix = count_light
original_render = toon_render.ToonRenderEngine.render
original_draw_scene = toon_render.ToonRenderEngine._draw_scene
original_material_info = toon_render.ToonRenderEngine._cached_material_info
scene_counts = []
material_preparations = []


def count_scene(self, *args, **kwargs):
    queues = args[5]
    scene_counts.append(sum(len(opaque) + len(transparent)
                            for opaque, transparent in queues.values()))
    return original_draw_scene(self, *args, **kwargs)


toon_render.ToonRenderEngine._draw_scene = count_scene


def count_material_info(self, material):
    material_preparations.append(material.name if material else None)
    return original_material_info(self, material)


toon_render.ToonRenderEngine._cached_material_info = count_material_info


def test(self, depsgraph):
    import gpu

    offscreen = gpu.types.GPUOffScreen(96, 48, format='RGBA16F')
    try:
        with offscreen.bind():
            gpu.state.viewport_set(0, 0, 96, 48)
            self._panorama_shadow_reuse = {}
            self._panorama_scene_items = {}
            self._draw_panorama_viewport(
                depsgraph, depsgraph.scene_eval.camera, 96, 48, [],
                (0, 0, 96, 48))
            assert len(self._panorama_shadow_reuse) == 2, self._panorama_shadow_reuse
            assert counts == {'point': 6, 'spot': 1}, counts
            assert scene_counts == [1, 1, 0, 0, 0, 0], scene_counts
            assert len(material_preparations) == 2, material_preparations
            view_front = depsgraph.scene_eval.camera.matrix_world.inverted()
            view_back = (depsgraph.scene_eval.camera.matrix_world
                         @ toon_render.panorama.FACE_ROTATIONS[1]).inverted()
            front = self._collect_scene_items(depsgraph, view_front,
                                              self._viewport_batches)
            back = self._collect_scene_items(depsgraph, view_back,
                                             self._viewport_batches)
            front_depths = sorted(item[2] for pair in front.values()
                                  for queue in pair for item in queue)
            back_depths = sorted(item[2] for pair in back.values()
                                 for queue in pair for item in queue)
            assert front_depths == back_depths == [-3.0, 3.0]
            base_items = [item for pair in self._panorama_scene_items['queues'].values()
                          for queue in pair for item in queue]
            transparent = [item[:6] + ('BLEND',) + item[7:]
                           for item in base_items]
            self._panorama_scene_items = {'queues': {0.0: ([], transparent)}}
            front_order = [item[5].object_pointer for item in
                           self._collect_scene_items(depsgraph, view_front,
                                                     self._viewport_batches)[0.0][1]]
            back_order = [item[5].object_pointer for item in
                          self._collect_scene_items(depsgraph, view_back,
                                                    self._viewport_batches)[0.0][1]]
            assert front_order == list(reversed(back_order)), (front_order, back_order)
            assert len(material_preparations) == 2, material_preparations
            print('PANORAMA_SHADOW_REUSE_OK', bpy.app.version_string, counts,
                  scene_counts, material_preparations, flush=True)
    finally:
        self._panorama_shadow_reuse = None
        self._panorama_scene_items = None
        toon_render.shadows._point_face_matrix = point_matrices
        toon_render.shadows._light_matrix = light_matrices
        toon_render.ToonRenderEngine._draw_scene = original_draw_scene
        toon_render.ToonRenderEngine._cached_material_info = original_material_info
        toon_render.gpu_compat.forget_shaders(self._shaders.values())
        self._shaders = {}
        if self._viewport_panorama_buffers:
            for buffer in self._viewport_panorama_buffers[1]:
                buffer.free()
            self._viewport_panorama_buffers = None
        for buffers in self._viewport_shadow_buffers.values():
            if isinstance(buffers, dict):
                continue
            for buffer in buffers:
                buffer.free()
        self._viewport_shadow_buffers.clear()
        offscreen.free()
    original_render(self, depsgraph)


toon_render.ToonRenderEngine.render = test
bpy.ops.render.render()
