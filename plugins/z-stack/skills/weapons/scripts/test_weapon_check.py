"""python3 -m unittest test_weapon_check   (from this directory; standard library only)

Builds a small correct GLB in memory, breaks one thing at a time and expects exactly that check to fail."""
import copy
import json
import os
import struct
import sys
import tempfile
import unittest
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import weapon_check as wc  # noqa: E402

SPEC = {"root": "gun", "max_triangles": 4, "max_materials": 1, "max_texture": 64, "length_m": 1.0, "meshes": ["gun", "trigger"],
        "empties": ["muzzle_point"], "positions": {"trigger": [0, .1, 0]}}


def png(size):
    def chunk(k, d):
        return struct.pack('>I', len(d)) + k + d + struct.pack('>I', zlib.crc32(k + d))
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', size, size, 8, 0, 0, 0, 0)) + chunk(b'IEND', b'')


class Scene:
    """A one metre long square, facing +Y in glTF axes, with a small trigger and a muzzle empty."""
    def __init__(self):
        self.pos = [(-.1, 0, .5), (.1, 0, .5), (.1, 0, -.5), (-.1, 0, -.5)]
        self.nor = [(0, 1, 0)] * 4
        self.tan = [(1, 0, 0, 1)] * 4
        self.uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
        self.idx = [0, 1, 2, 0, 2, 3]
        self.nodes = [{'name': 'gun', 'mesh': 0, 'children': [1, 2]}, {'name': 'trigger', 'mesh': 1, 'translation': [0, 0, -.1]},
                      {'name': 'muzzle_point', 'translation': [0, 0, -.5]}]
        self.materials = [{'name': 'gold', 'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}, 'metallicRoughnessTexture': {'index': 0}},
                           'normalTexture': {'index': 0}}]
        self.size = 64

    def write(self, path):
        blob, views, acc = b'', [], []

        def view(d):
            nonlocal blob
            blob += b'\0' * (-len(blob) % 4)
            views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(d)})
            blob += d
            return len(views) - 1

        def add(rows, kind, code='f', ct=5126):
            flat = [v for r in rows for v in (r if isinstance(r, tuple) else (r,))]
            acc.append({'bufferView': view(struct.pack('<%d%s' % (len(flat), code), *flat)), 'componentType': ct, 'count': len(rows), 'type': kind})
            return len(acc) - 1

        def prim(scale):
            return {'attributes': {'POSITION': add([tuple(c * scale for c in p) for p in self.pos], 'VEC3'), 'NORMAL': add(self.nor, 'VEC3'),
                                   'TANGENT': add(self.tan, 'VEC4'), 'TEXCOORD_0': add(self.uv, 'VEC2')},
                    'indices': add(self.idx, 'SCALAR', 'H', 5123), 'material': 0}
        meshes = [{'primitives': [prim(1)]}, {'primitives': [prim(.1)]}]
        img = view(png(self.size))
        g = {'asset': {'version': '2.0'}, 'nodes': self.nodes, 'meshes': meshes, 'accessors': acc, 'bufferViews': views, 'materials': self.materials,
             'images': [{'name': 'all', 'bufferView': img, 'mimeType': 'image/png'}], 'textures': [{'source': 0}]}
        blob += b'\0' * (-len(blob) % 4)
        g['buffers'] = [{'byteLength': len(blob)}]
        j = json.dumps(g).encode()
        j += b' ' * (-len(j) % 4)
        with open(path, 'wb') as f:
            f.write(b'glTF' + struct.pack('<II', 2, 28 + len(j) + len(blob)) + struct.pack('<I', len(j)) + b'JSON' + j + struct.pack('<I', len(blob)) + b'BIN\0' + blob)


class WeaponCheck(unittest.TestCase):
    def failures(self, change=None, spec=None):
        s = Scene()
        if change:
            change(s)
        with tempfile.TemporaryDirectory() as t:
            s.write(t + '/a.glb')
            return {n for ok, n, _ in wc.judge(wc.measure(t + '/a.glb'), spec or SPEC) if not ok}

    def test_good_file_passes(self):
        self.assertEqual(self.failures(), set())

    def test_flipped(self):
        self.assertEqual(self.failures(lambda s: s.idx.__setitem__(slice(0, 3), [0, 2, 1])), {'flipped triangles'})

    def test_zero_area(self):
        self.assertEqual(self.failures(lambda s: s.idx.__setitem__(slice(0, 3), [0, 1, 1])), {'zero-area triangles'})

    def test_zero_tangent(self):
        self.assertEqual(self.failures(lambda s: s.tan.__setitem__(0, (0, 0, 0, 1))), {'unit normals'})

    def test_nan_normal(self):
        self.assertIn('unit normals', self.failures(lambda s: s.nor.__setitem__(0, (float('nan'), 0, 0))))

    def test_uv_outside(self):
        self.assertEqual(self.failures(lambda s: s.uv.__setitem__(0, (-.1, 0))), {'UVs in 0-1'})

    def test_scale_left_on_part(self):
        self.assertEqual(self.failures(lambda s: s.nodes[1].update(scale=[2, 2, 2])), {'applied transforms'})

    def test_stray_and_missing_parts(self):
        self.assertEqual(self.failures(lambda s: s.nodes[0].update(children=[1])), {'hierarchy'})
        self.assertEqual(self.failures(lambda s: s.nodes[2].update(name='tip')), {'named parts'})

    def test_pivot_moved(self):
        self.assertEqual(self.failures(lambda s: s.nodes[1].update(translation=[0, 0, 0])), {'pivots'})

    def test_texture_too_big_and_missing_map(self):
        self.assertEqual(self.failures(lambda s: setattr(s, 'size', 128)), {'textures'})
        self.assertEqual(self.failures(lambda s: s.materials[0].pop('normalTexture')), {'PBR maps'})

    def test_limits(self):
        spec = copy.deepcopy(SPEC)
        spec.update(max_triangles=3, max_materials=0, length_m=.9)
        self.assertEqual(self.failures(spec=spec), {'triangles', 'materials', 'length'})

    def test_truncated_file_is_unreadable(self):
        with tempfile.TemporaryDirectory() as t:
            Scene().write(t + '/a.glb')
            with open(t + '/a.glb', 'r+b') as f:
                f.truncate(200)
            with self.assertRaises(ValueError):
                wc.measure(t + '/a.glb')


if __name__ == '__main__':
    unittest.main()
