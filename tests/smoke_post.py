"""Exercise the World post-effect stack and an outline render."""

from pathlib import Path
import sys
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
scene.render.resolution_x = 96
scene.render.resolution_y = 96
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
world = scene.world
assert world is not None


def render_pixels(name):
    path = Path(__file__).with_name('smoke_post_' + name + '.png')
    scene.render.filepath = str(path)
    bpy.context.view_layer.update()
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path), check_existing=False)
    pixels = tuple(image.pixels)
    bpy.data.images.remove(image)
    return pixels


plain = render_pixels('plain')
assert bpy.ops.toon_render.add_post_effect() == {'FINISHED'}
first = world.toon_effects[0]
first.color = (0.0, 0.0, 0.0)
first.thickness = 2.0
outlined = render_pixels('outline')
changed = sum(1 for x, y in zip(plain, outlined) if abs(x - y) > 0.03)
print('outline changed channels', changed)
assert changed > 50

first.enabled = False
disabled = render_pixels('disabled')
assert max(abs(x - y) for x, y in zip(plain, disabled)) < 0.01
first.enabled = True
first.color = (1.0, 0.0, 0.0)
assert bpy.ops.toon_render.add_post_effect() == {'FINISHED'}
world.toon_effects[1].color = (0.0, 0.0, 1.0)
two_effects = render_pixels('two_effects')
assert sum(abs(x - y) for x, y in zip(outlined, two_effects)) > 10.0
assert bpy.ops.toon_render.move_post_effect(direction='UP') == {'FINISHED'}
reordered = render_pixels('reordered')
assert sum(abs(x - y) for x, y in zip(two_effects, reordered)) > 10.0

blend_path = Path(__file__).with_name('smoke_post.blend')
bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
bpy.ops.wm.open_mainfile(filepath=str(blend_path))
scene = bpy.context.scene
reloaded = bpy.context.scene.world
assert len(reloaded.toon_effects) == 2
assert tuple(reloaded.toon_effects[0].color) == (0.0, 0.0, 1.0)
assert tuple(reloaded.toon_effects[1].color) == (1.0, 0.0, 0.0)
for effect in reloaded.toon_effects:
    effect.enabled = False
baseline = render_pixels('removed_baseline')
for effect in reloaded.toon_effects:
    effect.enabled = True
assert bpy.ops.toon_render.remove_post_effect() == {'FINISHED'}
assert bpy.ops.toon_render.remove_post_effect() == {'FINISHED'}
removed = render_pixels('removed')
assert max(abs(x - y) for x, y in zip(baseline, removed)) < 0.01
print('TOON_POST_SMOKE_OK')
