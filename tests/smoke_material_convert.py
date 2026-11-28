"""Check simple Principled conversion and conservative rejection."""

from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

toon_render.register()
scene = bpy.context.scene
assert hasattr(bpy.types, 'VIEW3D_MT_toon_render')
cube = bpy.data.objects['Cube']
source = bpy.data.materials.new('Source Simple')
source.use_nodes = True
nodes = source.node_tree.nodes
links = source.node_tree.links
principled = next(n for n in nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled')
principled.inputs['Roughness'].default_value = 0.3
principled.inputs['Metallic'].default_value = 0.2
principled.inputs['Alpha'].default_value = 0.8
principled.inputs['Emission Color'].default_value = (0.1, 0.05, 0.0, 1.0)
principled.inputs['Emission Strength'].default_value = 1.0
color_image = bpy.data.images.new('Conversion Color', width=2, height=2, alpha=True)
color_image.pixels[:] = (0.8, 0.2, 0.1, 0.7) * 4
color_texture = nodes.new('ShaderNodeTexImage')
color_texture.image = color_image
reroute = nodes.new('NodeReroute')
links.new(color_texture.outputs['Color'], reroute.inputs[0])
links.new(reroute.outputs[0], principled.inputs['Base Color'])
links.new(color_texture.outputs['Alpha'], principled.inputs['Alpha'])
uv = nodes.new('ShaderNodeUVMap')
uv.uv_map = 'UVMap'
mapping = nodes.new('ShaderNodeMapping')
mapping.vector_type = 'POINT'
mapping.inputs['Scale'].default_value = (3.0, 2.0, 1.0)
mapping.inputs['Location'].default_value = (0.2, 0.1, 0.0)
links.new(uv.outputs['UV'], mapping.inputs['Vector'])
links.new(mapping.outputs['Vector'], color_texture.inputs['Vector'])
nodes.new('ShaderNodeValToRGB')  # Disconnected nodes must not block conversion.
normal_image = bpy.data.images.new('Conversion Normal', width=2, height=2, alpha=True)
normal_image.pixels[:] = (0.5, 0.5, 1.0, 1.0) * 4
normal_texture = nodes.new('ShaderNodeTexImage')
normal_texture.image = normal_image
normal = nodes.new('ShaderNodeNormalMap')
normal.inputs['Strength'].default_value = 0.7
links.new(normal_texture.outputs['Color'], normal.inputs['Color'])
links.new(normal.outputs['Normal'], principled.inputs['Normal'])
cube.data.materials.clear()
cube.data.materials.append(source)

bpy.ops.mesh.primitive_cube_add(location=(3, 0, 0))
shared = bpy.context.object
shared.data.materials.append(source)
bpy.ops.mesh.primitive_cube_add(location=(-3, 0, 0))
complex_obj = bpy.context.object
complex_material = bpy.data.materials.new('Source Complex')
complex_material.use_nodes = True
complex_bsdf = next(n for n in complex_material.node_tree.nodes
                    if n.bl_idname == 'ShaderNodeBsdfPrincipled')
noise = complex_material.node_tree.nodes.new('ShaderNodeTexNoise')
complex_material.node_tree.links.new(noise.outputs['Fac'],
                                     complex_bsdf.inputs['Base Color'])
complex_obj.data.materials.append(complex_material)
bpy.ops.mesh.primitive_cube_add(location=(0, -3, 0))
mixed_obj = bpy.context.object
mixed_material = bpy.data.materials.new('Source Mixed')
mixed_material.use_nodes = True
mixed_bsdf = next(n for n in mixed_material.node_tree.nodes
                  if n.bl_idname == 'ShaderNodeBsdfPrincipled')
mixed_texture = mixed_material.node_tree.nodes.new('ShaderNodeTexImage')
mixed_texture.image = color_image
extra_texture = mixed_material.node_tree.nodes.new('ShaderNodeTexImage')
extra_texture.image = normal_image
mix = mixed_material.node_tree.nodes.new('ShaderNodeMix')
mix.data_type = 'RGBA'
mix.blend_type = 'MULTIPLY'
vertex_color = mixed_material.node_tree.nodes.new('ShaderNodeVertexColor')
mixed_material.node_tree.links.new(mixed_texture.outputs['Color'], mix.inputs['A'])
mixed_material.node_tree.links.new(vertex_color.outputs['Color'], mix.inputs['B'])
mixed_material.node_tree.links.new(mix.outputs['Result'], mixed_bsdf.inputs['Base Color'])
mixed_obj.data.materials.append(mixed_material)
bpy.ops.mesh.primitive_cube_add(location=(0, -6, 0))
plain_obj = bpy.context.object
plain_material = bpy.data.materials.new('Source Plain')
plain_material.use_nodes = True
plain_bsdf = next(n for n in plain_material.node_tree.nodes
                  if n.bl_idname == 'ShaderNodeBsdfPrincipled')
plain_bsdf.inputs['Base Color'].default_value = (0.2, 0.4, 0.6, 1.0)
plain_obj.data.materials.append(plain_material)
bpy.ops.mesh.primitive_cube_add(location=(0, 3, 0))
partial_obj = bpy.context.object
partial_material = source.copy()
partial_material.name = 'Source Partial'
partial_bsdf = next(n for n in partial_material.node_tree.nodes
                    if n.bl_idname == 'ShaderNodeBsdfPrincipled')
partial_noise = partial_material.node_tree.nodes.new('ShaderNodeTexNoise')
partial_material.node_tree.links.new(partial_noise.outputs['Fac'],
                                     partial_bsdf.inputs['Roughness'])
partial_obj.data.materials.append(partial_material)

assert bpy.ops.toon_render.convert_materials() == {'FINISHED'}
converted = cube.active_material
assert converted != source and converted.toon_tree
assert shared.active_material == converted
assert complex_obj.active_material != complex_material
assert partial_obj.active_material != partial_material
assert mixed_obj.active_material != mixed_material
mixed_tree = mixed_obj.active_material.toon_tree
assert sum(n.bl_idname == 'ToonImageTextureNode' for n in mixed_tree.nodes) == 2
mixed_surface = next(n for n in mixed_tree.nodes if n.bl_idname == 'ToonSurfaceNode')
assert mixed_surface.inputs['Color'].is_linked
assert mixed_surface.inputs['Color'].links[0].from_node.image == color_image
assert plain_obj.active_material != plain_material
plain_surface = next(n for n in plain_obj.active_material.toon_tree.nodes
                     if n.bl_idname == 'ToonSurfaceNode')
assert tuple(round(v, 2) for v in plain_surface.inputs['Color'].default_value) == (0.2, 0.4, 0.6, 1.0)
partial_surface = next(n for n in partial_obj.active_material.toon_tree.nodes
                       if n.bl_idname == 'ToonSurfaceNode')
assert partial_surface.inputs['Color'].is_linked
assert not partial_surface.inputs['Roughness'].is_linked
assert source in bpy.data.materials[:]
tree = converted.toon_tree
surface = next(n for n in tree.nodes if n.bl_idname == 'ToonSurfaceNode')
assert abs(surface.inputs['Roughness'].default_value - 0.3) < 0.001
assert abs(surface.inputs['Metalness'].default_value - 0.2) < 0.001
assert surface.inputs['Color'].is_linked and surface.inputs['Alpha'].is_linked
assert surface.inputs['Normal'].is_linked
assert abs(surface.inputs['Emissive'].default_value[0] - 0.1) < 0.001
toon_images = [n for n in tree.nodes if n.bl_idname == 'ToonImageTextureNode']
assert len(toon_images) == 2
assert {n.image for n in toon_images} == {color_image, normal_image}
toon_uv = next(n for n in tree.nodes if n.bl_idname == 'ToonUVNode')
assert toon_uv.uv_map == 'UVMap'
toon_mapping = next(n for n in tree.nodes if n.bl_idname == 'ToonMappingNode')
assert tuple(round(v, 3) for v in toon_mapping.mapping_scale) == (3.0, 2.0, 1.0)
assert tuple(round(v, 3) for v in toon_mapping.mapping_location) == (0.2, 0.1, 0.0)
assert toon_mapping.inputs['Vector'].is_linked
toon_normal = next(n for n in tree.nodes if n.bl_idname == 'ToonNormalMapNode')
assert abs(toon_normal.inputs['Strength'].default_value - 0.7) < 0.001

class CacheProbe:
    _cached_material_info = toon_render.ToonRenderEngine._cached_material_info

    def __init__(self):
        self._material_graph_cache = {}


probe = CacheProbe()
first_graph = probe._cached_material_info(converted)[0][0]
assert probe._cached_material_info(converted)[0][0] is first_graph
revision = toon_render.toon_nodes.tree_revision(tree)
surface.inputs['Roughness'].default_value = 0.42
assert toon_render.toon_nodes.tree_revision(tree) > revision
updated_graph = probe._cached_material_info(converted)[0][0]
assert updated_graph is not first_graph
assert probe._cached_material_info(converted)[0][0] is updated_graph

class ViewProbe:
    view_update = toon_render.ToonRenderEngine.view_update

    def __init__(self):
        self._viewport_batches = {123: 'existing vertex buffer'}
        self._viewport_dynamic_keys = set()
        self._viewport_batch_frames = {}
        self._viewport_textures = {}
        self._material_graph_cache = {}
        self._blur_graph_cache = {}

    def tag_redraw(self):
        pass


view_probe = ViewProbe()
update = SimpleNamespace(id=tree, is_updated_geometry=True)
view_probe.view_update(SimpleNamespace(scene=scene),
                       SimpleNamespace(updates=[update]))
assert view_probe._viewport_batches[123] == 'existing vertex buffer'

# A second invocation must leave already converted materials alone.
assert bpy.ops.toon_render.convert_materials() == {'FINISHED'}
assert cube.active_material == converted

scene.render.engine = 'TOON_RENDER'
scene.view_settings.view_transform = 'Standard'
scene.render.resolution_x = 32
scene.render.resolution_y = 32
scene.render.resolution_percentage = 100
with tempfile.TemporaryDirectory() as folder:
    scene.render.filepath = str(Path(folder) / 'converted.png')
    original_compile = toon_render._material_surface
    compilation_count = {}

    def counted_compile(material):
        key = material.original.as_pointer() if material else 0
        compilation_count[key] = compilation_count.get(key, 0) + 1
        return original_compile(material)

    toon_render._material_surface = counted_compile
    try:
        bpy.ops.render.render(write_still=True)
    finally:
        toon_render._material_surface = original_compile
    assert Path(scene.render.filepath).exists()
    assert compilation_count[converted.as_pointer()] == 1, compilation_count
print('TOON_MATERIAL_CONVERT_OK', bpy.app.version_string,
      converted.name, len(toon_images))
