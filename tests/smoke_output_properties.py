"""Check native Output Properties visibility and final image dimensions."""

from pathlib import Path
import sys
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
assert all('TOON_RENDER' in panel.COMPAT_ENGINES
           for panel in toon_render._OUTPUT_PANELS)

scene.render.resolution_x = 96
scene.render.resolution_y = 64
scene.render.resolution_percentage = 50
scene.render.fps = 30
scene.frame_start = 3
scene.frame_end = 21
scene.frame_step = 2
scene.render.image_settings.file_format = 'PNG'
path = Path(__file__).with_name('smoke_output_properties.png')
scene.render.filepath = str(path)
bpy.ops.render.render(write_still=True)
image = bpy.data.images.load(str(path), check_existing=False)
assert tuple(image.size) == (48, 32), tuple(image.size)
bpy.data.images.remove(image)
assert (scene.render.fps, scene.frame_start, scene.frame_end,
        scene.frame_step) == (30, 3, 21, 2)

toon_render.unregister()
assert all('TOON_RENDER' not in panel.COMPAT_ENGINES
           for panel in toon_render._OUTPUT_PANELS)
print('TOON_OUTPUT_PROPERTIES_SMOKE_OK')
