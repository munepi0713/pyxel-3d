from pyxel.cube import Mat4, Node


class SmoothNode(Node):
    """
    スムーズシェーディング（Gouraud / Phong）の共通部分

    Pyxel Cube の Shading は面単位のフラットシェーディングなので、代わりに
    「頂点ごとのUVを三角形内で補間し、テクスチャの色を引く」機能を利用する。
    テクスチャに明るさの番号を入れておけば、UV を頂点法線から決めるだけで、
    ピクセル単位の補間・Zバッファ・描画をすべて Pyxel Cube に任せられる。

    明るさの番号から色への変換は、ColorScheme の表が行う。
    """

    has_faces = True

    def __init__(self, geometry, color_scheme):
        super().__init__()
        self.shading = color_scheme.texture_table
        self.max_step = color_scheme.STEP_COUNT - 1
        self.triangles = geometry.create_triangles()
        self.vertex_normals = geometry.vertex_normals
        self.image = None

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
