"""Verify sprite cell selection, Scene Time, Real Time and sprite alpha."""

from pathlib import Path
import sys
import time
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
scene.view_settings.view_transform = 'Standard'
scene.render.resolution_x = 64
scene.render.resolution_y = 64
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
cube = bpy.data.objects['Cube']
material = toon_render.toon_nodes.create_material(cube)
tree = material.toon_tree
output = next(node for node in tree.nodes if node.bl_idname == 'ToonMaterialOutputNode')
surface = next(node for node in tree.nodes if node.bl_idname == 'ToonSurfaceNode')
sheet = bpy.data.images.new('Test Sprite Sheet', width=2, height=2, alpha=True)
# Blender stores image pixels from the bottom row upward.
sheet.pixels[:] = (
    0.0, 0.0, 1.0, 1.0,  # bottom left: blue, frame 2
    1.0, 1.0, 0.0, 0.25, # bottom right: yellow, frame 3
    1.0, 0.0, 0.0, 1.0,  # top left: red, frame 0
    0.0, 1.0, 0.0, 1.0,  # top right: green, frame 1
)
sheet.update()
flip = tree.nodes.new('ToonFlipBookNode')
flip.image = sheet
flip.columns = 2
flip.rows = 2
tree.links.new(flip.outputs['Color'], output.inputs['Color'])


def render_case(name):
    path = Path(__file__).with_name('smoke_flipbook_' + name + '.png')
    scene.render.filepath = str(path)
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path), check_existing=False)
    offset = (32 * 64 + 32) * 4
    color = tuple(image.pixels[offset:offset + 4])
    bpy.data.images.remove(image)
    path.unlink()
    print(name, tuple(round(value, 3) for value in color))
    return color


expected = ((1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 0))
for frame in range(4):
    flip.inputs['Frame'].default_value = frame
    color = render_case('manual_' + str(frame))
    assert all(abs(color[index] - expected[frame][index]) < 0.08
               for index in range(3)), (frame, color)

flip.start_frame = 1
flip.end_frame = 2
flip.inputs['Frame'].default_value = 0
assert render_case('clamp_start')[1] > 0.9
flip.inputs['Frame'].default_value = 1
assert render_case('clamp_end')[2] > 0.9
flip.inputs['Frame'].default_value = 2
assert render_case('loop')[1] > 0.9

clock = tree.nodes.new('ToonTimeNode')
clock.source = 'SCENE'
tree.links.new(clock.outputs['Seconds'], flip.inputs['Frame'])
scene.frame_set(scene.frame_start + scene.render.fps)
assert render_case('direct_time')[2] > 0.9
tree.links.remove(flip.inputs['Frame'].links[0])
speed = tree.nodes.new('ToonMathNode')
speed.operation = 'MULTIPLY'
speed.inputs['Value 2'].default_value = scene.render.fps / scene.render.fps_base
tree.links.new(clock.outputs['Seconds'], speed.inputs['Value'])
tree.links.new(speed.outputs['Result'], flip.inputs['Frame'])
for frame, channel in ((scene.frame_start, 1), (scene.frame_start + 1, 2),
                       (scene.frame_start + 2, 1)):
    scene.frame_set(frame)
    color = render_case('scene_' + str(frame))
    assert color[channel] > 0.9, (frame, color)

clock.source = 'REALTIME'
graph = toon_render.toon_graph.compile_material(material, output, surface)
assert graph.time_sources
time_name = next(iter(graph.time_sources))


class ShaderProbe:
    def __init__(self):
        self.values = {}

    def uniform_float(self, name, value):
        self.values[name] = value

    def uniform_sampler(self, name, value):
        pass


probe = ShaderProbe()
graph.bind(probe, lambda kind, source: None)
first = probe.values[time_name]
time.sleep(0.06)
graph.bind(probe, lambda kind, source: None)
assert probe.values[time_name] > first + 0.04
assert tree.as_pointer() in toon_render.toon_nodes._time_tree_ids

tree.links.remove(flip.inputs['Frame'].links[0])
flip.start_frame = 0
flip.end_frame = 3
flip.inputs['Frame'].default_value = 3
tree.links.new(flip.outputs['Alpha'], output.inputs['Alpha'])
scene.toon_transparent = True
assert 0.2 < render_case('alpha')[3] < 0.3
print('TOON_FLIPBOOK_TIME_SMOKE_OK')
