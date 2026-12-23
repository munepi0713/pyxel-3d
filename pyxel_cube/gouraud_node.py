import pyxel
from color_scheme import MAX_STEP
from light import lambert
from smooth_node import SmoothNode

IMAGE_WIDTH = MAX_STEP + 1


class GouraudNode(SmoothNode):
    """
    Gouraud シェーディング

    - 頂点ごとに明るさを計算し、三角形内で補間する
    - テクスチャは横方向に明るさの番号 0, 1, 2, ... を並べただけの表で、
      U が明るさになる
    """

    def __init__(self, geometry, light, color_scheme):
        super().__init__(geometry, color_scheme)
        self.light = light
        self.image = pyxel.Image(IMAGE_WIDTH, 1)
        self.image.data_ptr()[:] = list(range(IMAGE_WIDTH))

    def normal_to_uv(self, normal):
        # 明るさ 0〜1 を、左端のピクセルの中央〜右端のピクセルの中央に対応させる
        x = lambert(normal, self.light_dir) * MAX_STEP + 0.5
        return (x / IMAGE_WIDTH, 0.5)

    def on_draw(self):
        self.light_dir = self.light.direction
        super().on_draw()
