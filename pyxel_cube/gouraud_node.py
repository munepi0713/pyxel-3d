import pyxel
from smooth_node import SmoothNode


class GouraudNode(SmoothNode):
    """
    Gouraud シェーディング

    - 頂点ごとに明るさを計算し、三角形内で補間する
    - テクスチャは横方向に明るさの番号 0, 1, 2, ... を並べただけの表で、
      U が明るさになる
    """

    def __init__(self, geometry, light, color_scheme, ambient=0.25):
        super().__init__(geometry, color_scheme)
        self.light = light
        self.light_dir = light.direction
        self.ambient = ambient

        width = self.max_step + 1
        self.image = pyxel.Image(width, 1)
        self.image.data_ptr()[:] = list(range(width))

        # 明るさ 0〜1 を、左端のピクセルの中央〜右端のピクセルの中央に対応させる
        self.u_scale = self.max_step / width
        self.u_offset = 0.5 / width

    def normal_to_uv(self, normal):
        diffuse = max(0.0, normal.dot(self.light_dir))
        intensity = min(1.0, self.ambient + diffuse * (1.0 - self.ambient))
        return (intensity * self.u_scale + self.u_offset, 0.5)

    def on_draw(self):
        self.light_dir = self.light.direction
        super().on_draw()
