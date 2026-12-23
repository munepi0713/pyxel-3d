from pyxel.cube import Mat4, Node


class SmoothNode(Node):
    """
    スムーズシェーディング（Gouraud / Phong）の共通部分

    Pyxel Cube の Shading は面単位のフラットシェーディングなので、代わりに
    「頂点ごとのUVを三角形内で補間し、テクスチャの色を引く」機能を利用する。
    テクスチャに明るさの番号を入れておけば、UV を頂点法線から決めるだけで、
    ピクセル単位の補間・Zバッファ・描画をすべて Pyxel Cube に任せられる。

    明るさの番号から色への変換は、Material の表が行う。
    """

    def __init__(self, geometry, material, diffuse_max=1.0):
        super().__init__()
        self.shading = material.texture_table(diffuse_max)
        self.triangles = geometry.create_triangles()
        self.points = geometry.points
        self.vertex_normals = geometry.vertex_normals
        self.image = None

    def vertex_uv(self, point, normal):
        """頂点（ローカル座標系）と単位法線（カメラ座標系）から、UVを決める"""
        raise NotImplementedError

    def on_draw(self):
        # 法線をローカル座標系からカメラ座標系に変換する行列（逆転置行列）
        camera_transform = self.effective_camera.transform
        normal_mat = camera_transform.to_local(self.world_transform).transpose()

        uvs = []
        for point, normal in zip(self.points, self.vertex_normals):
            normal = normal.to_world_dir(normal_mat).normalize()
            uvs += self.vertex_uv(point, normal)
        self.triangles.uvs[:] = uvs

        self.prim(Mat4.IDENTITY, self.triangles, self.image)
