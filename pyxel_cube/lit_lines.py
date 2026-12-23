from pyxel.cube import Vec3


class LitLines:
    """
    光の当たり方に応じて明るさが変わる線

    1本の線は1色で描き（ディザリングはしない）、明るさは線の中央の法線で決める。
    """

    def __init__(self, geometry, light, color_scheme, ambient=0.25):
        self.light = light
        self.ambient = ambient
        self.color_scheme = color_scheme

        # 線の一覧: (始点, 終点, 中央の法線)
        self.lines = []
        for i0, i1 in geometry.edges:
            p0, p1 = Vec3(*geometry.points[i0]), Vec3(*geometry.points[i1])
            n0, n1 = geometry.vertex_normals[i0], geometry.vertex_normals[i1]
            self.lines.append((p0, p1, (n0 + n1).normalize()))

    def draw(self, node):
        """node の on_draw の中から呼び出して、node の座標系で描画する"""
        # すべての法線をカメラ座標系に変換する代わりに、
        # 光源の方向を カメラ → ワールド → ローカル座標系 に変換する
        light_dir = (
            self.light.direction.to_world_dir(node.effective_camera.transform)
            .to_local_dir(node.world_transform)
            .normalize()
        )

        ambient = self.ambient
        diffuse = 1.0 - ambient
        line_color = self.color_scheme.line_color
        for start, end, normal in self.lines:
            intensity = ambient + max(0.0, normal.dot(light_dir)) * diffuse
            node.line(start, end, line_color(min(1.0, intensity)))
