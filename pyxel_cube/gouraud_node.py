import pyxel
from smooth_node import SmoothNode


class GouraudNode(SmoothNode):
    """
    Gouraud シェーディング

    - 頂点ごとに明るさを計算し、三角形内で補間する
    - テクスチャは横方向に番号 0, 1, 2, ... を並べただけの表で、U が明るさになる
    """

    def __init__(
        self, geometry, light, ambient=0.2, shade_levels=8, dithering=False
    ):
        super().__init__(geometry, shade_levels, dithering)
        self.light = light
        self.light_dir = light.direction
        self.ambient = ambient

        self.image = pyxel.Image(self.step_count, 1)
        self.image.data_ptr()[:] = list(range(self.step_count))

    def normal_to_uv(self, normal):
        diffuse = max(0.0, normal.dot(self.light_dir))
        intensity = min(1.0, self.ambient + diffuse * (1.0 - self.ambient))
        return (intensity * (self.step_count - 1) / self.step_count, 0.5)

    def on_draw(self):
        self.light_dir = self.light.direction
        super().on_draw()
