"""Check that panorama face culling never removes a sampled cube face."""

import math
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from toon_render import panorama


camera = bpy.context.scene.camera.data
camera.type = 'PANO'
axes = np.stack([np.asarray(rotation.to_3x3(), dtype=np.float64)[:, 2]
                 for rotation in panorama.FACE_ROTATIONS])


def check(label, expected=None):
    visible = panorama.visible_face_indices(camera)
    if expected is not None:
        assert visible == expected, (label, visible, expected)
    missing = set()
    for v in np.linspace(0, 1, 201):
        for u in np.linspace(0, 1, 401):
            ray = panorama.unproject_direction(u, v, camera, (0, 0, 1, 1))
            if ray is None:
                continue
            owner = int(np.argmax(-axes @ np.asarray(ray)))
            if owner not in visible:
                missing.add(owner)
    assert not missing, (label, visible, missing)
    print('FACE_CULL', label, visible, flush=True)


camera.panorama_type = 'EQUIRECTANGULAR'
for label, lon, lat, expected in (
    ('full', (-math.pi, math.pi), (-math.pi / 2, math.pi / 2), tuple(range(6))),
    ('front', (-0.1, 0.1), (-0.1, 0.1), (0,)),
    ('right', (1.5, 1.6), (-0.1, 0.1), (2,)),
    ('back', (3.0, 3.1), (-0.1, 0.1), (1,)),
    ('pole', (-0.1, 0.1), (1.4, 1.5), (4,)),
    ('seam', (3.0, 3.3), (-0.1, 0.1), (1,)),
    ('wrapped', (6.2, 6.4), (-0.1, 0.1), (0,)),
):
    camera.longitude_min, camera.longitude_max = lon
    camera.latitude_min, camera.latitude_max = lat
    check(label, expected)

camera.panorama_type = 'FISHEYE_EQUISOLID'
for label, fov, expected in (
    ('fisheye_60', math.pi / 3, (0,)),
    ('fisheye_180', math.pi, (0, 2, 3, 4, 5)),
    ('fisheye_360', 2 * math.pi, tuple(range(6))),
):
    camera.fisheye_fov = fov
    check(label, expected)

print('PANORAMA_FACE_CULL_OK', bpy.app.version_string, flush=True)
