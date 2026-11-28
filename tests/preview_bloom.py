"""Generate a larger Bloom image for visual inspection."""

from pathlib import Path
import sys
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
scene.view_settings.view_transform = 'Standard'
scene.render.resolution_x = 512
scene.render.resolution_y = 512
scene.render.resolution_percentage = 100
scene.toon_transparent = False
scene.world.toon_background_color = (0.0, 0.0, 0.0)
bpy.data.objects.remove(bpy.data.objects['Cube'], do_unlink=True)
bpy.data.objects['Light'].hide_render = True
bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=0.5)
sphere = bpy.context.object
material = toon_render.toon_nodes.create_material(sphere)
material.toon_unlit = True
surface = next(node for node in material.toon_tree.nodes
               if node.bl_idname == 'ToonSurfaceNode')
surface.inputs['Color'].default_value = (0.0, 0.0, 0.0, 1.0)
surface.inputs['Emissive'].default_value = (1.0, 1.0, 1.0, 1.0)
bpy.ops.toon_render.add_post_effect(effect_type='BLOOM')
effect = scene.world.toon_effects[-1]
effect.bloom_radius = 100.0
effect.bloom_strength = 3.0
effect.bloom_resolution = 75
scene.render.filepath = str(Path(__file__).with_name('bloom_preview.png'))
bpy.ops.render.render(write_still=True)
print('TOON_BLOOM_PREVIEW_OK', scene.render.filepath)
