"""Exercise the GPU-only panoramic viewport path inside a render GPU context."""

from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
scene.toon_viewport_resolution = 50
scene.view_settings.view_transform = 'Standard'
scene.render.resolution_x = 64
scene.render.resolution_y = 64
scene.camera.location = (0, 0, 0)
scene.camera.rotation_euler = (0, 0, 0)
scene.camera.data.type = 'PANO'
scene.camera.data.panorama_type = 'FISHEYE_EQUISOLID'
bpy.data.objects['Cube'].location = (0, 0, -3)
material = toon_render.toon_nodes.create_material(bpy.data.objects['Cube'])
material.toon_unlit = True
surface = next(node for node in material.toon_tree.nodes
               if node.bl_idname == 'ToonSurfaceNode')
surface.inputs['Color'].default_value = (1, 0, 0, 1)

original_render = toon_render.ToonRenderEngine.render


def test_gpu_viewport(self, depsgraph):
    import gpu

    offscreen = gpu.types.GPUOffScreen(96, 96, format='RGBA16F')
    try:
        with offscreen.bind():
            gpu.state.viewport_set(0, 0, 96, 96)
            framebuffer = gpu.state.active_framebuffer_get()
            for iteration in range(2):
                self._panorama_scene_items = {}
                self._panorama_shadow_reuse = {}
                self._draw_panorama_viewport(depsgraph, depsgraph.scene_eval.camera,
                                             96, 96, [], (10, 10, 76, 76))
                expected = self._panorama_face_size(
                    depsgraph.scene_eval.camera.data, 76, 76,
                    depsgraph.scene_eval.camera.data.toon_panorama_viewport_quality
                    * 0.5)
                assert self._viewport_panorama_buffers[0] == (expected, False)
                with framebuffer.bind():
                    center = tuple(framebuffer.read_color(48, 48, 1, 1, 4, 0, 'FLOAT')[0][0])
                print('GPU_VIEWPORT_EQUISOLID', iteration, center, flush=True)
                if iteration == 0:
                    for index, face in enumerate(self._viewport_panorama_buffers[1]):
                        with face.bind():
                            samples = [tuple(gpu.state.active_framebuffer_get().read_color(
                                x, face.height // 2, 1, 1, 4, 0, 'FLOAT')[0][0])
                                       for x in (0, face.width // 4, face.width // 2,
                                                 3 * face.width // 4, face.width - 1)]
                        print('GPU_VIEWPORT_FACE', index, samples, flush=True)
                assert center[0] > 0.5 and center[3] > 0.9, center
            surface.inputs['Emissive'].default_value = (1.0, 0.2, 0.0, 1.0)
            effect = scene.world.toon_effects.add()
            effect.effect_type = 'BLOOM'
            effect.bloom_radius = 20.0
            for iteration in range(2):
                self._panorama_scene_items = {}
                self._panorama_shadow_reuse = {}
                self._draw_panorama_viewport(depsgraph, depsgraph.scene_eval.camera,
                                             96, 96, [effect], (10, 10, 76, 76))
                assert self._viewport_panorama_buffers[0] == (expected, True)
                assert self._viewport_panorama_bloom_buffers is not None
                with framebuffer.bind():
                    center = tuple(framebuffer.read_color(48, 48, 1, 1, 4, 0, 'FLOAT')[0][0])
                assert center[0] > 0.5, center
    finally:
        self._panorama_scene_items = None
        self._panorama_shadow_reuse = None
        toon_render.gpu_compat.forget_shaders(self._shaders.values())
        self._shaders = {}
        if self._viewport_panorama_buffers:
            for buffer in self._viewport_panorama_buffers[1]:
                buffer.free()
            self._viewport_panorama_buffers = None
        if self._viewport_panorama_bloom_buffers:
            for buffer in self._viewport_panorama_bloom_buffers[1]:
                buffer.free()
            self._viewport_panorama_bloom_buffers = None
        offscreen.free()
    original_render(self, depsgraph)


toon_render.ToonRenderEngine.render = test_gpu_viewport
bpy.ops.render.render()
print('TOON_PANORAMA_VIEWPORT_SMOKE_OK', bpy.app.version_string)
