#!/usr/bin/env python3
"""Checks a weapon GLB against its spec without Blender. Standard library only, Python 3.9+.

    python3 weapon_check.py rifle.glb --spec spec.json [--json report.json]
    python3 weapon_check.py --example-spec

Positions in the spec use the modelling axes: metres, barrel or blade on +Y, up +Z (glTF stores that as -Z and +Y).
Exit code 0 when every check passes, 1 when one fails, 2 when the file cannot be read.
"""
import argparse
import array
import json
import math
import struct
import sys

EXAMPLE = {
    "root": "rifle",
    "max_triangles": 30000,
    "max_materials": 3,
    "max_texture": 2048,
    "length_m": 0.88,
    "length_tolerance_m": 0.005,
    "meshes": ["rifle", "magazine", "charging_handle", "trigger", "safety_selector"],
    "empties": ["muzzle_point", "eject_point"],
    "positions": {"rifle": [0, 0, 0], "trigger": [0, 0, 0]},
    "position_tolerance_m": 0.002,
}
KIND = {5120: ('b', 1), 5121: ('B', 1), 5122: ('h', 2), 5123: ('H', 2), 5125: ('I', 4), 5126: ('f', 4)}
WIDTH = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


class Glb:
    def __init__(self, path):
        with open(path, 'rb') as f:
            b = f.read()
        if len(b) < 20 or b[:4] != b'glTF' or struct.unpack('<I', b[8:12])[0] != len(b):
            raise ValueError('not a complete GLB file')
        n, _ = struct.unpack('<II', b[12:20])
        self.g = json.loads(b[20:20 + n])
        self.bin = b[20 + n + 8:]
        need = set(self.g.get('extensionsRequired', [])) & {'KHR_draco_mesh_compression', 'EXT_meshopt_compression'}
        if need:
            raise ValueError('compressed geometry (%s): check the uncompressed export' % ', '.join(need))

    def view(self, i):
        v = self.g['bufferViews'][i]
        o = v.get('byteOffset', 0)
        return self.bin[o:o + v['byteLength']], v.get('byteStride')

    def read(self, i):
        """Accessor as a list of tuples (plain numbers for scalars)."""
        a = self.g['accessors'][i]
        if 'sparse' in a or 'bufferView' not in a:
            raise ValueError('sparse accessors are not supported')
        data, stride = self.view(a['bufferView'])
        code, size = KIND[a['componentType']]
        w = WIDTH[a['type']]
        o, step = a.get('byteOffset', 0), stride or size * w
        if step == size * w:
            q = array.array(code, data[o:o + step * a['count']])
            if sys.byteorder == 'big':
                q.byteswap()
        else:
            q = [v for k in range(a['count']) for v in struct.unpack_from('<%d%s' % (w, code), data, o + k * step)]
        return list(q) if w == 1 else list(zip(*[iter(q)] * w))


def picture_size(b):
    if b[:8] == b'\x89PNG\r\n\x1a\n':
        return struct.unpack('>II', b[16:24])
    if b[:2] == b'\xff\xd8':
        i = 2
        while i + 9 < len(b):
            if b[i] != 0xff:
                i += 1
                continue
            m = b[i + 1]
            if 0xc0 <= m <= 0xcf and m not in (0xc4, 0xc8, 0xcc):
                h, w = struct.unpack('>HH', b[i + 5:i + 9])
                return w, h
            i += 2 + (struct.unpack('>H', b[i + 2:i + 4])[0] if m not in (0xff, 0x01) and not 0xd0 <= m <= 0xd9 else 0)
    return None


def matmul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def local(n):
    if 'matrix' in n:
        m = n['matrix']
        return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    t, (x, y, z, w), s = n.get('translation', (0, 0, 0)), n.get('rotation', (0, 0, 0, 1)), n.get('scale', (1, 1, 1))
    r = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
         [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
         [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    return [[r[i][j] * s[j] for j in range(3)] + [t[i]] for i in range(3)] + [[0, 0, 0, 1]]


def identity(n):
    if 'matrix' in n:
        m = local(n)
        return all(abs(m[i][j] - (i == j)) < 1e-4 for i in range(3) for j in range(3))
    q, s = n.get('rotation', (0, 0, 0, 1)), n.get('scale', (1, 1, 1))
    return abs(abs(q[3]) - 1) < 1e-5 and all(abs(v - 1) < 1e-4 for v in s)


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def measure(path):
    f = Glb(path)
    g = f.g
    out = {'file': path, 'megabytes': round((len(f.bin) + 28) / 1e6, 1), 'nodes': {}, 'materials': {}, 'images': {}, 'triangles': 0}
    up = {c: i for i, n in enumerate(g['nodes']) for c in n.get('children', [])}
    world = {}

    def place(i):
        if i not in world:
            m = local(g['nodes'][i])
            world[i] = matmul(place(up[i]), m) if i in up else m
        return world[i]
    lo, hi = [math.inf] * 3, [-math.inf] * 3
    for i, n in enumerate(g['nodes']):
        m = place(i)
        d = {'parent': g['nodes'][up[i]].get('name') if i in up else None, 'mesh': 'mesh' in n, 'identity': identity(n),
             'at': [round(m[0][3], 5), round(-m[2][3], 5), round(m[1][3], 5)], 'triangles': 0, 'flipped': 0, 'flat': 0,
             'bad_normals': 0, 'bad_tangents': 0, 'uv_outside': 0, 'missing': []}
        for p in g['meshes'][n['mesh']]['primitives'] if 'mesh' in n else ():
            at = p['attributes']
            d['missing'] += [k for k in ('NORMAL', 'TANGENT', 'TEXCOORD_0') if k not in at and k not in d['missing']]
            P = f.read(at['POSITION'])
            idx = f.read(p['indices']) if 'indices' in p else list(range(len(P)))
            N = f.read(at['NORMAL']) if 'NORMAL' in at else None
            d['triangles'] += len(idx) // 3
            for a, b, c in zip(*[iter(idx)] * 3):
                k = cross(sub(P[b], P[a]), sub(P[c], P[a]))
                if dot(k, k) < 1e-24:
                    d['flat'] += 1
                elif N and dot(k, N[a]) + dot(k, N[b]) + dot(k, N[c]) < 0:
                    d['flipped'] += 1
            if N:
                d['bad_normals'] += sum(not abs(dot(v, v) - 1) < .02 for v in N)
            if 'TANGENT' in at:
                d['bad_tangents'] += sum(not abs(dot(v, v) - 1) < .02 for v in f.read(at['TANGENT']))
            if 'TEXCOORD_0' in at:
                d['uv_outside'] += sum(not (-1e-4 <= v[0] <= 1.0001 and -1e-4 <= v[1] <= 1.0001) for v in f.read(at['TEXCOORD_0']))
            for q in P:
                for r in range(3):
                    v = m[r][0] * q[0] + m[r][1] * q[1] + m[r][2] * q[2] + m[r][3]
                    lo[r], hi[r] = min(lo[r], v), max(hi[r], v)
        out['triangles'] += d['triangles']
        out['nodes'][n.get('name', 'node%d' % i)] = d
    out['size_m'] = {'length': round(hi[2] - lo[2], 4), 'height': round(hi[1] - lo[1], 4), 'width': round(hi[0] - lo[0], 4)}
    for k, im in enumerate(g.get('images', [])):
        size = picture_size(f.view(im['bufferView'])[0]) if 'bufferView' in im else None
        out['images'][im.get('name', 'image%d' % k)] = list(size) if size else None
    for m in g.get('materials', []):
        q = m.get('pbrMetallicRoughness', {})
        out['materials'][m.get('name', '?')] = [k for k, on in (('base colour', 'baseColorTexture' in q), ('metallic-roughness', 'metallicRoughnessTexture' in q),
                                                                ('normal', 'normalTexture' in m), ('occlusion', 'occlusionTexture' in m)) if on]
    return out


def judge(r, s):
    rows = []

    def row(name, ok, text):
        rows.append((bool(ok), name, text))
    nodes, ms = r['nodes'], {k: v for k, v in r['nodes'].items() if v['mesh']}
    total = lambda k: sum(v[k] for v in ms.values())
    if 'max_triangles' in s:
        row('triangles', r['triangles'] <= s['max_triangles'], '%d of %d' % (r['triangles'], s['max_triangles']))
    if 'max_materials' in s:
        row('materials', len(r['materials']) <= s['max_materials'], '%d of %d' % (len(r['materials']), s['max_materials']))
    row('PBR maps', r['materials'] and all({'base colour', 'metallic-roughness', 'normal'} <= set(v) for v in r['materials'].values()),
        '; '.join('%s: %s' % (k, ', '.join(v) or 'none') for k, v in r['materials'].items()))
    big = {k: v for k, v in r['images'].items() if v is None or ('max_texture' in s and max(v) > s['max_texture'])}
    row('textures', r['images'] and not big, '%d embedded, largest %s' % (len(r['images']), max((max(v) for v in r['images'].values() if v), default=0)) + (', problem: %s' % big if big else ''))
    if 'length_m' in s:
        tol = s.get('length_tolerance_m', .005)
        row('length', abs(r['size_m']['length'] - s['length_m']) <= tol, '%.4f m, wanted %.4f +- %.4f' % (r['size_m']['length'], s['length_m'], tol))
    lost = [n for n in s.get('meshes', []) if n not in ms] + [n for n in s.get('empties', []) if n not in nodes or nodes[n]['mesh']]
    row('named parts', not lost, 'all present' if not lost else 'missing or wrong type: ' + ', '.join(lost))
    if 'root' in s:
        def rooted(n):
            while n in nodes and n != s['root']:
                n = nodes[n]['parent']
            return n == s['root']
        stray = [n for n in nodes if not rooted(n)]
        row('hierarchy', s['root'] in nodes and not stray, 'everything under %s' % s['root'] if not stray else 'outside %s: %s' % (s['root'], ', '.join(stray)))
    turned = [n for n, v in nodes.items() if not v['identity']]
    row('applied transforms', not turned, 'rotation 0, scale 1' if not turned else 'not applied: ' + ', '.join(turned))
    tol = s.get('position_tolerance_m', .002)
    off = [n for n, p in s.get('positions', {}).items() if n not in nodes or math.dist(nodes[n]['at'], p) > tol]
    if s.get('positions'):
        row('pivots', not off, '%d where the spec puts them' % len(s['positions']) if not off else 'wrong place: ' + ', '.join('%s at %s' % (n, nodes.get(n, {}).get('at')) for n in off))
    row('mesh attributes', not any(v['missing'] for v in ms.values()), 'normals, tangents and UVs' if not any(v['missing'] for v in ms.values()) else str({k: v['missing'] for k, v in ms.items() if v['missing']}))
    row('flipped triangles', total('flipped') == 0, str(total('flipped')))
    row('zero-area triangles', total('flat') == 0, str(total('flat')))
    row('unit normals', total('bad_normals') + total('bad_tangents') == 0, '%d bad normals, %d bad tangents' % (total('bad_normals'), total('bad_tangents')))
    row('UVs in 0-1', total('uv_outside') == 0, '%d outside' % total('uv_outside'))
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('glb', nargs='?')
    ap.add_argument('--spec', help='JSON file; see --example-spec')
    ap.add_argument('--json', help='also write the measurements and verdicts here')
    ap.add_argument('--example-spec', action='store_true')
    a = ap.parse_args()
    if a.example_spec:
        print(json.dumps(EXAMPLE, indent=2))
        return 0
    if not a.glb:
        ap.error('give a .glb file')
    try:
        r = measure(a.glb)
        spec = json.load(open(a.spec)) if a.spec else {}
    except (OSError, ValueError, KeyError, struct.error) as e:
        print('cannot read: %s' % e, file=sys.stderr)
        return 2
    rows = judge(r, spec)
    for n, v in r['nodes'].items():
        print('%-18s parent %-10s %6d triangles  at x %+.4f y %+.4f z %+.4f' % (n, v['parent'] or '-', v['triangles'], *v['at']))
    print('size %(length).4f long, %(height).4f high, %(width).4f wide (m)' % r['size_m'], '| %.1f MB' % r['megabytes'])
    for ok, name, text in rows:
        print('%s  %-20s %s' % ('PASS' if ok else 'FAIL', name, text))
    if a.json:
        json.dump(dict(r, checks=[dict(ok=o, name=n, detail=t) for o, n, t in rows]), open(a.json, 'w'), indent=1)
    return 0 if all(q[0] for q in rows) else 1


if __name__ == '__main__':
    sys.exit(main())
