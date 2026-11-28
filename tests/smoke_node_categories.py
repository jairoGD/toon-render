"""Verify every Toon node appears in exactly one Add submenu."""

from pathlib import Path
from types import SimpleNamespace
import sys
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import toon_render

toon_render.register()
nodes = toon_render.toon_nodes
scene = bpy.context.scene
scene.render.engine = 'TOON_RENDER'


class Layout:
    def __init__(self):
        self.menus = []

    def menu(self, name):
        self.menus.append(name)


layout = Layout()
context = SimpleNamespace(space_data=SimpleNamespace(tree_type='ToonRenderNodeTree'))
nodes._draw_add_menu(SimpleNamespace(layout=layout), context)
expected_menus = (nodes.TOON_MT_add_shader, nodes.TOON_MT_add_texture,
                  nodes.TOON_MT_add_color, nodes.TOON_MT_add_utilities)
assert layout.menus == [menu.__name__ for menu in expected_menus], layout.menus

groups = []
original = nodes._add_toon_node_type
try:
    nodes._add_toon_node_type = lambda _layout, name: groups[-1].append(name)
    for menu in expected_menus:
        groups.append([])
        menu.draw(SimpleNamespace(layout=layout), context)
finally:
    nodes._add_toon_node_type = original

all_nodes = [name for group in groups for name in group]
assert len(all_nodes) == len(set(all_nodes)) and len(all_nodes) >= 17, groups
assert 'ToonAdditiveNode' in groups[0]
assert 'ToonShadowMaskNode' in groups[0]
assert 'ToonMaterialOutputNode' in groups[0]
assert 'ToonImageTextureNode' in groups[1]
assert 'ToonMixColorNode' in groups[2]
assert 'ToonMathNode' in groups[3]
print('TOON_NODE_CATEGORIES_SMOKE_OK', groups)
