"""Writes the finished example meshes (.msh) with elements that GeoMsh does not make:  uv run examples/make.py"""
import struct
from collections import Counter
from math import cos, pi, sin
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Gmsh's number of the type, and the faces (or sides)
QUAD, TRI = (3, [(0, 1), (1, 2), (2, 3), (3, 0)]), (2, [(0, 1), (1, 2), (2, 0)])
TET = (4, [(1, 2, 3), (0, 3, 2), (0, 1, 3), (0, 2, 1)])
HEX = (5, [(0, 3, 2, 1), (0, 1, 5, 4), (0, 4, 7, 3), (1, 2, 6, 5), (2, 3, 7, 6), (4, 5, 6, 7)])
PRISM = (6, [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (0, 3, 5, 2), (1, 2, 5, 4)])
PYRAMID = (7, [(0, 1, 4), (3, 0, 4), (1, 2, 4), (2, 3, 4), (0, 3, 2, 1)])


class Mesh:
    def __init__(self):
        self.points, self.index, self.cells = [], {}, []

    def point(self, *x):
        key = tuple(round(c, 9) + 0.0 for c in x)
        if key not in self.index:
            self.index[key] = len(self.points)
            self.points.append(key)
        return self.index[key]

    def add(self, kind, region, nodes):
        self.cells.append((kind, region, list(nodes)))

    def write(self, name, dim, names, side):
        """side(center, regions) gives the attribute of a face between these regions, or None."""
        faces = {}
        for (_, local), region, v in self.cells:
            for f in local:
                nodes = [v[i] for i in f]
                faces.setdefault(tuple(sorted(nodes)), (nodes, []))[1].append(region)
        sides = []
        for nodes, regions in faces.values():
            assert len(regions) < 3
            center = [sum(self.points[v][k] for v in nodes) / len(nodes) for k in range(3)]
            a = side(center, sorted(regions))
            assert a or len(regions) == 2, f"no attribute at {center}"
            if a:
                sides.append(({2: 1, 3: 2, 4: 3}[len(nodes)], a, nodes))
        elements = sorted(sides, key=lambda e: e[0]) + sorted(((k[0], r, v) for k, r, v in self.cells), key=lambda e: e[0])
        o = bytearray(b"$MeshFormat\n2.2 1 8\n" + struct.pack("<i", 1) + b"\n$EndMeshFormat\n$PhysicalNames\n%d\n" % len(names))
        o += "".join(f'{d} {a} "{n}"\n' for (d, a), n in names.items()).encode()
        o += b"$EndPhysicalNames\n$Nodes\n%d\n" % len(self.points)
        for i, x in enumerate(self.points):
            o += struct.pack("<i3d", i + 1, *x)
        o += b"\n$EndNodes\n$Elements\n%d\n" % len(elements)
        count, last = Counter(e[0] for e in elements), None
        for i, (kind, a, v) in enumerate(elements):
            if kind != last:
                o += struct.pack("<3i", kind, count[kind], 2)
                last = kind
            o += struct.pack(f"<{3 + len(v)}i", i + 1, a, a, *(n + 1 for n in v))
        o += b"\n$EndElements\n"
        (HERE / name).write_bytes(o)
        print(f"{name}: {len(self.points)} nodes, {len(self.cells)} elements, {len(sides)} sides, {len(o) // 1024} KB")


def disk(rings, n=8):
    """Quadrilaterals of a disk: a rounded square in the middle, and rings of the given radii around it."""
    r0 = rings[0]

    def inner(i, j):
        x, y = 2 * i / n - 1, 2 * j / n - 1
        # between a square and a circle
        s, c = 0.55 * r0, r0
        round_ = (x * (1 - y * y / 2) ** 0.5, y * (1 - x * x / 2) ** 0.5)
        t = max(abs(x), abs(y))
        w = 0.35 * t
        return tuple((1 - w) * s * a + w * c * b for a, b in zip((x, y), round_))

    rim = [(i, 0) for i in range(n)] + [(n, j) for j in range(n)] + [(i, n) for i in range(n, 0, -1)] + [(0, j) for j in range(n, 0, -1)]
    out = [(0, [inner(i, j), inner(i + 1, j), inner(i + 1, j + 1), inner(i, j + 1)]) for i in range(n) for j in range(n)]
    rows = [[inner(*p) for p in rim]]
    for r in rings:
        rows.append([(r * cos(a), r * sin(a)) for a in (2 * pi * k / len(rim) - 0.75 * pi for k in range(len(rim)))])
    for k, (a, b) in enumerate(zip(rows, rows[1:])):
        for i in range(len(rim)):
            j = (i + 1) % len(rim)
            out.append((k, [a[i], b[i], b[j], a[j]]))
    return out


def pipe():
    """A pipe with a bend, filled with a liquid: hexahedra"""
    m, bend, steps = Mesh(), 3.0, 20
    straight = [(0, -2 + 2 * i / 6) for i in range(6)] + [(pi / 2 * i / steps, 0) for i in range(steps)] + [(pi / 2, 2 * i / 6) for i in range(7)]

    def place(p, at):
        angle, along = at
        r = bend + p[0]
        x, y = bend - r * cos(angle), r * sin(angle)
        return m.point(x + along * sin(angle), y + along * cos(angle), p[1])

    for ring, quad in disk([0.72, 0.85, 0.94, 1.0, 1.1, 1.2]):
        for a, b in zip(straight, straight[1:]):
            m.add(HEX, 2 if ring >= 4 else 1, [place(p, a) for p in quad] + [place(p, b) for p in quad])

    def side(c, regions):
        if len(regions) == 2:
            return 4 if regions == [1, 2] else None
        return 1 if abs(c[1] + 2) < 1e-6 else 2 if abs(c[0] - bend - 2) < 1e-6 else 3

    m.write("pipe_hex.msh", 3, {(3, 1): "liquid", (3, 2): "wall", (2, 1): "inlet", (2, 2): "outlet", (2, 3): "outside", (2, 4): "inner_wall"}, side)


def chip():
    """Thin layers with a strip of metal: prisms, which may be much flatter than good tetrahedra"""
    m = Mesh()
    xs = [-5, -4, -3.2, -2.5, -2, -1.6, -1.3, -1, -0.75, -0.5, -0.25, 0, 0.25, 0.5, 0.75, 1, 1.3, 1.6, 2, 2.5, 3.2, 4, 5]
    ys = [-4 + 0.8 * i for i in range(11)]
    zs = [-1.5, -1, -0.6, -0.3, -0.1, 0, 0.05, 0.1, 0.3, 0.6, 1, 1.6, 2.4]
    for x0, x1 in zip(xs, xs[1:]):
        for y0, y1 in zip(ys, ys[1:]):
            c = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            o = ((x0 + x1) / 2, (y0 + y1) / 2)
            for i in range(4):
                t = [c[i], c[(i + 1) % 4], o]
                for z0, z1 in zip(zs, zs[1:]):
                    region = 2 if z1 <= 0 else 3 if z1 <= 0.1 and abs(o[0]) < 1 else 1
                    m.add(PRISM, region, [m.point(*p, z) for z in (z0, z1) for p in t])

    def side(c, regions):
        if len(regions) == 2:
            return 3 if regions in ([1, 3], [2, 3]) else None
        return 1 if abs(c[2] + 1.5) < 1e-9 else 2

    m.write("chip_prism.msh", 3, {(3, 1): "air", (3, 2): "substrate", (3, 3): "metal", (2, 1): "ground", (2, 2): "walls", (2, 3): "metal_surface"}, side)


def box():
    """Hexahedra below and tetrahedra above, with pyramids between them"""
    m, n, low, high = Mesh(), 8, 4, 8

    def split(q):  # both neighbors choose the same diagonal
        k = q.index(min(q))
        q = q[k:] + q[:k]
        return [q[0], q[1], q[2]], [q[0], q[2], q[3]]

    for i in range(n):
        for j in range(n):
            for k in range(high):
                v = [m.point(i + a, j + b, k + c) for c in (0, 1) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
                if k < low:
                    m.add(HEX, 1, v)
                    continue
                o = m.point(i + 0.5, j + 0.5, k + 0.5)
                for f in HEX[1]:
                    q = [v[a] for a in f][::-1]  # seen from inside
                    if k == low and not all(m.points[p][2] == k + 1 for p in q):
                        m.add(PYRAMID, 2, q + [o])
                    else:
                        for t in split(q):
                            m.add(TET, 2 if k == low else 3, t + [o])

    def side(c, regions):
        if len(regions) == 2:
            return None
        return 1 if c[2] == 0 else 2 if c[2] == high else 3

    m.write("box_mixed.msh", 3, {(3, 1): "hexahedra", (3, 2): "transition", (3, 3): "tetrahedra", (2, 1): "bottom", (2, 2): "top", (2, 3): "around"}, side)


def coax():
    """A coaxial cable: quadrilaterals that get finer towards the wire"""
    m, n, layers = Mesh(), 64, 14
    radii = [0.8 * (3 / 0.8) ** (i / layers) for i in range(layers + 1)]
    for i in range(n):
        for k, (r, s) in enumerate(zip(radii, radii[1:])):
            a, b = 2 * pi * i / n, 2 * pi * (i + 1) / n
            m.add(QUAD, 1 if k < 7 else 2, [m.point(q * cos(t), q * sin(t), 0) for q, t in ((r, a), (s, a), (s, b), (r, b))])

    def side(c, regions):
        return None if len(regions) == 2 else 2 if c[0] ** 2 + c[1] ** 2 < 1 else 1

    m.write("coax_quad2d.msh", 2, {(2, 1): "insulation", (2, 2): "filling", (1, 1): "shield", (1, 2): "wire"}, side)


def plate():
    """Layers of quadrilaterals at a wall, and triangles above"""
    m, n = Mesh(), 32
    wall = lambda x: 0.35 * sin(x) ** 2 if 0 < x < pi else 0.0
    xs = [-1.5 + 6.2 * i / n for i in range(n + 1)]
    heights = [0, 0.02, 0.05, 0.095, 0.16, 0.25]
    low = [[m.point(x, wall(x) + h, 0) for x in xs] for h in heights]
    for a, b in zip(low, low[1:]):
        for i in range(n):
            m.add(QUAD, 1, [a[i], a[i + 1], b[i + 1], b[i]])
    rows, k = [low[-1]], 11
    for j in range(1, k + 1):
        t = j / k
        # Every second row is moved by half a step
        shift = [0.5 * (a + b) for a, b in zip(xs, xs[1:])]
        row = xs if j % 2 == 0 else [xs[0]] + shift + [xs[-1]]
        rows.append([m.point(x, (1 - t) * (wall(x) + heights[-1]) + t * 2.6, 0) for x in row])
    for j, (a, b) in enumerate(zip(rows, rows[1:])):
        i = l = 0
        while i + 1 < len(a) or l + 1 < len(b):
            # The next triangle has its new point as far left as possible
            if l + 1 == len(b) or i + 1 < len(a) and m.points[a[i + 1]][0] < m.points[b[l + 1]][0]:
                m.add(TRI, 2, [a[i], a[i + 1], b[l]])
                i += 1
            else:
                m.add(TRI, 2, [a[i], b[l + 1], b[l]])
                l += 1

    def side(c, regions):
        if len(regions) == 2:
            return None
        if abs(c[0] - xs[0]) < 1e-6 or abs(c[0] - xs[-1]) < 1e-6:
            return 2
        return 3 if abs(c[1] - 2.6) < 1e-6 else 1

    m.write("layers_mixed2d.msh", 2, {(2, 1): "layers", (2, 2): "flow", (1, 1): "wall", (1, 2): "ends", (1, 3): "top"}, side)


pipe(), chip(), box(), coax(), plate()
