"""Smoke test for the dedicated node editor on Blender 4.5.9."""

from pathlib import Path
import sys
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

toon_render.register()
bpy.context.scene.render.engine = 'TOON_RENDER'
area = next(area for area in bpy.context.screen.areas if area.type == 'VIEW_3D')
with bpy.context.temp_override(area=area):
    assert bpy.ops.toon_render.open_editor() == {'FINISHED'}
assert area.spaces.active.tree_type == 'ToonRenderNodeTree'

with bpy.context.temp_override(area=area):
    assert bpy.ops.toon_render.new_material() == {'FINISHED'}

material = bpy.context.active_object.active_material
tree = material.toon_tree
assert tree.bl_idname == 'ToonRenderNodeTree'
assert sorted(node.bl_idname for node in tree.nodes) == [
    'ToonMaterialOutputNode', 'ToonSurfaceNode']
assert len(tree.links) == 1
assert area.spaces.active.tree_type == 'ToonRenderNodeTree'
assert area.spaces.active.node_tree == tree
assert toon_render.toon_nodes.ToonNodeTree.get_from_context(bpy.context)[0] == tree
surface = next(node for node in tree.nodes if node.bl_idname == 'ToonSurfaceNode')
surface.transparency_method = 'CUTOUT'
surface.cutout_threshold = 0.37
surface.blend_threshold = 0.19
surface.render_priority = 7.25
surface.transparency_overlap = False
blend_path = Path(__file__).with_name('smoke_editor.blend')
material_name = material.name
bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
bpy.ops.wm.open_mainfile(filepath=str(blend_path))
reloaded = bpy.data.materials[material_name]
assert reloaded.toon_tree is not None
assert sorted(node.bl_idname for node in reloaded.toon_tree.nodes) == [
    'ToonMaterialOutputNode', 'ToonSurfaceNode']
surface = next(node for node in reloaded.toon_tree.nodes if node.bl_idname == 'ToonSurfaceNode')
assert surface.transparency_method == 'CUTOUT'
assert abs(surface.cutout_threshold - 0.37) < 0.001
assert abs(surface.blend_threshold - 0.19) < 0.001
assert abs(surface.render_priority - 7.25) < 0.001
assert surface.transparency_overlap is False
print('TOON_EDITOR_SMOKE_OK')
