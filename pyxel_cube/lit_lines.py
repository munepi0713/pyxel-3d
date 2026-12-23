from pyxel.cube import Vec3


class LitLines:
    """
    光の当たり方に応じて明るさが変わる線

    Pyxel Cube の線は1本につき1色なので、辺を短い線分に分割し、
    線分ごとに法線を補間して明るさを決める。
    """

    def __init__(self, geometry, light, ambient=0.25, shade_levels=32, divisions=4):
        self.light = light
        self.ambient = ambient
        self.shade_levels = shade_levels

        # 線分の一覧: (始点, 終点, 中央の法線)
        self.segments = []
        for i0, i1 in geometry.edges:
            p0, p1 = Vec3(*geometry.points[i0]), Vec3(*geometry.points[i1])
            n0, n1 = geometry.vertex_normals[i0], geometry.vertex_normals[i1]
            for i in range(divisions):
                start = p0.lerp(p1, i / divisions)
                end = p0.lerp(p1, (i + 1) / divisions)
                normal = n0.lerp(n1, (i + 0.5) / divisions).normalize()
                self.segments.append((start, end, normal))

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
        max_shade = self.shade_levels - 1
        for start, end, normal in self.segments:
            intensity = ambient + max(0.0, normal.dot(light_dir)) * diffuse
            node.line(start, end, int(intensity * max_shade))
