from pyxel.cube import Mat4, Node, Shading


class SmoothNode(Node):
    """
    スムーズシェーディング（Gouraud / Phong）の共通部分

    Pyxel Cube の Shading は面単位のフラットシェーディングなので、代わりに
    「頂点ごとのUVを三角形内で補間し、テクスチャの色を引く」機能を利用する。
    テクスチャに明るさの表を入れておけば、UV を頂点法線から決めるだけで、
    ピクセル単位の補間・Zバッファ・描画をすべて Pyxel Cube に任せられる。

    テクスチャには色番号そのものではなく、0.5 階調刻みの番号（色番号の2倍）を
    入れておく。番号から色への変換は Shading の表が行うので、表を差し替えるだけで
    ディザリングの ON/OFF を切り替えられる。
    """

    def __init__(self, geometry, shade_levels, dithering):
        super().__init__()
        self.step_count = shade_levels * 2 - 1  # 0.5 階調刻みの番号の個数
        self.flat_table = self.create_shade_table(dithering=False)
        self.dither_table = self.create_shade_table(dithering=True)
        self.set_dithering(dithering)

        self.triangles = geometry.create_triangles()
        self.vertex_normals = geometry.vertex_normals
        self.image = None

    def create_shade_table(self, dithering):
        """
        0.5 階調刻みの番号 → 描画する2色 の表を作る

        Shading は「色番号 × 面の明るさ」から2色の組を引く表で、2色が異なると
        画面上で市松模様（ディザリング）になる。明るさはテクスチャに含まれて
        いるので、面の明るさによらず同じ2色を返すようにする。
        """
        table = Shading([0] * self.step_count)
        for step in range(self.step_count):
            color = step // 2
            # 端数が 0.5 の番号は、1つ上の色との市松模様にする
            pair = (color, color + step % 2) if dithering else (color, color)
            for level in range(Shading.LEVEL_COUNT):
                table[step, level] = pair
        return table

    def set_dithering(self, dithering):
        self.shading = self.dither_table if dithering else self.flat_table

    def normal_to_uv(self, normal):
        """カメラ座標系の単位法線を、テクスチャのUVに変換する"""
        raise NotImplementedError

    def on_draw(self):
        # 法線をローカル座標系からカメラ座標系に変換する行列（逆転置行列）
        camera_transform = self.effective_camera.transform
        normal_mat = (self.world_transform.inverse() * camera_transform).transpose()

        uvs = []
        for normal in self.vertex_normals:
            uvs += self.normal_to_uv(normal.to_world_dir(normal_mat).normalize())
        self.triangles.uvs[:] = uvs

        self.prim(Mat4.IDENTITY, self.triangles, self.image)
