import math

from pyxel.cube import Primitive, Vec3


class Geometry:
    """
    頂点と三角形 faces から、描画に使う Primitive を作るクラス。

    座標変換・クリッピング・投影・Zバッファは Pyxel Cube が行うので、
    ここで持つのは形状データだけでよい。
    """

    def __init__(self, points, faces):
        self.points = [Vec3(*point) for point in points]
        self.faces = faces
        self.edges = extract_edges(faces)
        self.vertex_normals = compute_vertex_normals(self.points, faces)

    # 面（三角形）の Primitive。uvs は頂点ごとに (0, 0) で初期化しておく
    def create_triangles(self):
        return Primitive(
            Primitive.MODE_TRIANGLES,
            [v for point in self.points for v in point],
            [i for face in self.faces for i in face],
            uvs=[0.0] * (len(self.points) * 2),
        )

    # 辺（線分）の Primitive
    def create_lines(self):
        return Primitive(
            Primitive.MODE_LINES,
            [v for point in self.points for v in point],
            [i for edge in self.edges for i in edge],
        )


def extract_edges(faces):
    """faces から辺を取り出す。隣り合う面が共有する辺は1本にまとめる"""
    edges = set()
    for i0, i1, i2 in faces:
        for a, b in ((i0, i1), (i1, i2), (i2, i0)):
            edges.add((min(a, b), max(a, b)))
    return sorted(edges)


def compute_vertex_normals(points, faces):
    """頂点を共有する面の法線を足し合わせて、頂点法線を求める"""
    normals = [Vec3.ZERO] * len(points)
    for face in faces:
        v0, v1, v2 = (points[i] for i in face)
        face_normal = (v1 - v0).cross(v2 - v0)
        for i in face:
            normals[i] += face_normal
    return [n.normalize() for n in normals]


def generate_sphere_mesh_with_faces(lat_steps=12, lon_steps=24):
    """
    半径 1 の球のメッシュ（頂点 + 三角形 faces）を生成する。

    返り値:
        points: [(x, y, z), ...]
        faces : [(i0, i1, i2), ...]    # CCW（反時計回り）で外側向き
    """
    # 北極、途中の緯度、南極の順に並べる。極の法線が正しく求まるように、
    # 極の頂点は経度ごとに分けず、1つずつにする
    points = [(0.0, 1.0, 0.0)]
    for lat in range(1, lat_steps):
        theta = math.pi * lat / lat_steps  # 0..π（北極→南極）
        for lon in range(lon_steps):
            phi = 2.0 * math.pi * lon / lon_steps  # 0..2π
            points.append(
                (
                    math.sin(theta) * math.cos(phi),
                    math.cos(theta),
                    math.sin(theta) * math.sin(phi),
                )
            )

    points.append((0.0, -1.0, 0.0))

    def idx(lat, lon):
        if lat == 0:
            return 0
        if lat == lat_steps:
            return len(points) - 1
        return 1 + (lat - 1) * lon_steps + lon % lon_steps

    # 四角形を2つの三角形に分割する。極でつぶれる三角形は作らない
    faces = []
    for lat in range(lat_steps):
        for lon in range(lon_steps):
            i0 = idx(lat, lon)
            i1 = idx(lat + 1, lon)
            i2 = idx(lat, lon + 1)
            i3 = idx(lat + 1, lon + 1)
            if lat > 0:
                faces.append((i0, i2, i1))
            if lat < lat_steps - 1:
                faces.append((i2, i3, i1))

    return points, faces


def generate_icosphere_mesh(subdivisions=2):
    """正二十面体を細分化して、半径 1 の球のメッシュを生成する（CCW で外側向き）"""
    t = (1.0 + math.sqrt(5.0)) / 2.0  # golden ratio

    def norm(x, y, z):
        length = math.hypot(x, y, z)
        return (x / length, y / length, z / length)

    # fmt: off
    verts = [
        norm(*v)
        for v in [
            (-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0),
            (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
            (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1),
        ]
    ]
    faces = [
        (0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11),
        (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
        (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9),
        (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1),
    ]
    # fmt: on

    midpoint_cache = {}

    def midpoint(i0, i1):
        """エッジの中点を球面上に生成し、キャッシュする"""
        key = (min(i0, i1), max(i0, i1))
        if key not in midpoint_cache:
            verts.append(norm(*(a + b for a, b in zip(verts[i0], verts[i1]))))
            midpoint_cache[key] = len(verts) - 1
        return midpoint_cache[key]

    for _ in range(subdivisions):
        new_faces = []
        for i0, i1, i2 in faces:
            a = midpoint(i0, i1)
            b = midpoint(i1, i2)
            c = midpoint(i2, i0)
            new_faces += [(i0, a, c), (i1, b, a), (i2, c, b), (a, b, c)]
        faces = new_faces

    return verts, faces
