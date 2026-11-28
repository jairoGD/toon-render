"""Verify the standard material-slot assignment workflow with Toon materials."""

from pathlib import Path
import sys
import bmesh
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
cube = bpy.data.objects['Cube']
assert toon_render.TOON_PT_material_slots.poll(bpy.context)

first = toon_render.toon_nodes.create_material(cube)
first.name = 'First Toon Material'
bpy.ops.object.material_slot_add()
assert len(cube.material_slots) == 2
cube.active_material_index = 1
second = toon_render.toon_nodes.create_material(cube)
second.name = 'Second Toon Material'
assert cube.material_slots[0].material == first
assert cube.material_slots[1].material == second

bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='DESELECT')
mesh = bmesh.from_edit_mesh(cube.data)
mesh.faces.ensure_lookup_table()
mesh.faces[0].select_set(True)
bmesh.update_edit_mesh(cube.data)
cube.active_material_index = 1
assert bpy.ops.object.material_slot_assign() == {'FINISHED'}
bpy.ops.object.mode_set(mode='OBJECT')
assigned = [polygon.material_index for polygon in cube.data.polygons]
assert assigned.count(1) == 1, assigned
assert assigned.count(0) == len(assigned) - 1, assigned

print('TOON_MATERIAL_SLOTS_SMOKE_OK', assigned)
