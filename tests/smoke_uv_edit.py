"""Build a deformed mesh batch while editing multiple UV maps."""

from pathlib import Path
import sys

import bmesh
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

toon_render.register()
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'
scene.render.resolution_x = scene.render.resolution_y = 32
cube = bpy.context.active_object
cube.shape_key_add(name='Basis')
cube.shape_key_add(name='Move')
first = cube.data.uv_layers.active
first.name = 'First UV'
cube.data.uv_layers.new(name='Second UV')
bpy.ops.object.mode_set(mode='EDIT')
edit_mesh = bmesh.from_edit_mesh(cube.data)
second = edit_mesh.loops.layers.uv.get('Second UV')
for face in edit_mesh.faces:
    for loop in face.loops:
        loop[second].uv = (0.75, 0.25)
bmesh.update_edit_mesh(cube.data)

original_render = toon_render.ToonRenderEngine.render


def check_edit(self, depsgraph):
    evaluated = cube.evaluated_get(bpy.context.evaluated_depsgraph_get())
    assert evaluated.mode == 'EDIT', evaluated.mode
    batches, deform_state = toon_render._mesh_batches(
        evaluated, (('toon_uv_test', 'Second UV'),), True)
    assert batches and deform_state is not None
    print('UV_EDIT_OK', bpy.app.version_string, len(batches), flush=True)
    original_render(self, depsgraph)


toon_render.ToonRenderEngine.render = check_edit
bpy.ops.render.render()
