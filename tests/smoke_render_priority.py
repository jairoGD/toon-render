"""Check that priority overrides only nearby camera-depth differences."""

from pathlib import Path
import sys
import tempfile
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
scene.toon_transparent = False
scene.world.toon_background_color = (0, 0, 0)
scene.camera.location = (0, 0, 0)
scene.camera.rotation_euler = (0, 0, 0)
scene.camera.data.type = 'PERSP'
bpy.data.objects['Cube'].hide_render = True
bpy.data.objects['Light'].hide_render = True


def plane(name, z, color):
    bpy.ops.mesh.primitive_plane_add(size=2, location=(0, 0, z))
    obj = bpy.context.object
    obj.name = name
    material = toon_render.toon_nodes.create_material(obj)
    material.toon_unlit = True
    surface = next(node for node in material.toon_tree.nodes
                   if node.bl_idname == 'ToonSurfaceNode')
    surface.inputs['Color'].default_value = (*color, 1)
    return obj, surface


near, near_surface = plane('Near red', -2.0, (1, 0, 0))
far, far_surface = plane('Far blue', -3.0, (0, 0, 1))

with tempfile.TemporaryDirectory() as folder:
    def center(label):
        path = Path(folder) / (label + '.png')
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(str(path), check_existing=False)
        index = (32 * 64 + 32) * 4
        pixel = tuple(image.pixels[index:index + 4])
        bpy.data.images.remove(image)
        return pixel

    baseline = center('baseline')
    assert baseline[0] > 0.8 and baseline[2] < 0.1, baseline
    far_surface.render_priority = 0.5
    too_small = center('too_small')
    assert too_small[0] > 0.8 and too_small[2] < 0.1, too_small
    far_surface.render_priority = 1.5
    overrides = center('overrides')
    assert overrides[2] > 0.8 and overrides[0] < 0.1, overrides
    far.location.z = -5.0
    distant = center('distant')
    assert distant[0] > 0.8 and distant[2] < 0.1, distant
    far.location.z = -3.0
    far_surface.inputs['Alpha'].default_value = 0.5
    blended = center('blended')
    assert blended[0] > 0.2 and blended[2] > 0.2, blended
    far_surface.render_priority = 0.0
    natural_blend = center('natural_blend')
    assert natural_blend[0] > 0.8 and natural_blend[2] < 0.1, natural_blend
    far_surface.inputs['Alpha'].default_value = 1.0
    scene.camera.data.type = 'ORTHO'
    scene.camera.data.ortho_scale = 3.0
    far_surface.render_priority = 0.5
    ortho_near = center('ortho_near')
    assert ortho_near[0] > 0.8 and ortho_near[2] < 0.1, ortho_near
    far_surface.render_priority = 1.5
    ortho_override = center('ortho_override')
    assert ortho_override[2] > 0.8 and ortho_override[0] < 0.1, ortho_override
    print('TOON_RENDER_PRIORITY_OK', bpy.app.version_string,
          baseline, too_small, overrides, distant, blended)
