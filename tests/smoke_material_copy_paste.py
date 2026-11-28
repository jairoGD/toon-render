"""Copy and paste independent Toon materials without Blender's native paste."""

from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
cube = bpy.data.objects['Cube']
material = toon_render.toon_nodes.create_material(cube)
material.name = 'Toon Copy Source'
surface = next(node for node in material.toon_tree.nodes
               if node.bl_idname == 'ToonSurfaceNode')
surface.inputs['Color'].default_value = (0.2, 0.4, 0.8, 1.0)
image = bpy.data.images.new('Copy Test Image', width=2, height=2, alpha=True)
image.pixels[:] = (0.2, 0.4, 0.8, 1.0) * 4
image.update()
texture = material.toon_tree.nodes.new('ToonImageTextureNode')
texture.image = image
texture.extension = 'CLIP'
controller = bpy.data.objects.new('Copy Test Controller', None)
scene.collection.objects.link(controller)
mapping = material.toon_tree.nodes.new('ToonMappingNode')
mapping.mapping_type = 'OBJECT_TRANSFORM'
mapping.mapping_object = controller
material.toon_tree.links.new(mapping.outputs['Vector'], texture.inputs['Vector'])
material.toon_tree.links.new(texture.outputs['Color'], surface.inputs['Color'])
properties = next(area for area in bpy.context.screen.areas if area.type == 'PROPERTIES')
properties.spaces.active.context = 'MATERIAL'
print('BEFORE_COPY', material.name, material.toon_tree.name, flush=True)
with bpy.context.temp_override(area=properties, object=cube, active_object=cube,
                               material=material):
    assert bpy.ops.toon_render.copy_material.poll()
    assert bpy.ops.toon_render.copy_material() == {'FINISHED'}
snapshot = toon_render.toon_nodes._material_clipboard[0]
assert snapshot is not material and snapshot.toon_tree is not material.toon_tree
surface.inputs['Color'].default_value = (0.9, 0.1, 0.1, 1.0)
with bpy.context.temp_override(area=properties, object=cube, active_object=cube):
    assert bpy.ops.toon_render.paste_material.poll()
    assert bpy.ops.toon_render.paste_material() == {'FINISHED'}
pasted = cube.active_material
assert pasted is not material and pasted.toon_tree is not material.toon_tree
assert pasted.toon_tree is not snapshot.toon_tree
assert len(pasted.toon_tree.links) == len(material.toon_tree.links)
pasted_texture = next(node for node in pasted.toon_tree.nodes
                      if node.bl_idname == 'ToonImageTextureNode')
pasted_mapping = next(node for node in pasted.toon_tree.nodes
                      if node.bl_idname == 'ToonMappingNode')
assert pasted_texture.image == image and pasted_texture.extension == 'CLIP'
assert pasted_mapping.mapping_object == controller
pasted_surface = next(node for node in pasted.toon_tree.nodes
                      if node.bl_idname == 'ToonSurfaceNode')
assert max(abs(a - b) for a, b in zip(
    pasted_surface.inputs['Color'].default_value, (0.2, 0.4, 0.8, 1.0))) < 1e-5
assert max(abs(a - b) for a, b in zip(
    surface.inputs['Color'].default_value, (0.9, 0.1, 0.1, 1.0))) < 1e-5
bpy.ops.object.material_slot_add()
with bpy.context.temp_override(area=properties, object=cube, active_object=cube):
    assert bpy.ops.toon_render.paste_material() == {'FINISHED'}
assert cube.active_material.toon_tree is not pasted.toon_tree
toon_render.unregister()
assert toon_render.toon_nodes._material_clipboard is None
print('TOON_MATERIAL_COPY_PASTE_OK', bpy.app.version_string, flush=True)
