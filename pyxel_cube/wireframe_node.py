from light import lambert
from pyxel.cube import Node


class WireframeNode(Node):
    """
    ワイヤーフレーム

    - クリッピングと投影は Pyxel Cube に任せる
    - 1本の線は1色で描き（ディザリングはしない）、明るさは線の中央の法線で決める
    """

    def __init__(self, geometry, light, color_scheme):
        super().__init__()
        self.light = light
        self.color_scheme = color_scheme

        # 線の一覧: (始点, 終点, 中央の法線)
        points, normals = geometry.points, geometry.vertex_normals
        self.lines = [
            (points[i0], points[i1], (normals[i0] + normals[i1]).normalize())
            for i0, i1 in geometry.edges
        ]

    def on_draw(self):
        # すべての法線をカメラ座標系に変換する代わりに、
        # 光源の方向を カメラ → ワールド → ローカル座標系 に変換する
        light_dir = (
            self.light.direction.to_world_dir(self.effective_camera.transform)
            .to_local_dir(self.world_transform)
            .normalize()
        )

        for start, end, normal in self.lines:
            color = self.color_scheme.line_color(lambert(normal, light_dir))
            self.line(start, end, color)
