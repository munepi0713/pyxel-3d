import pyxel
from smooth_node import SmoothNode


class GouraudNode(SmoothNode):
    """
    Gouraud シェーディング

    - 頂点ごとに明るさを計算し、三角形内で補間する
    - テクスチャは横方向に色 0, 1, 2, ... を並べただけの表で、U が明るさになる
    """

    def __init__(self, geometry, light, ambient=0.2, shade_levels=8):
        super().__init__(geometry)
        self.light = light
        self.light_dir = light.direction
        self.ambient = ambient
        self.shade_levels = shade_levels

        self.image = pyxel.Image(shade_levels, 1)
        for shade in range(shade_levels):
            self.image.pset(shade, 0, shade)

    def normal_to_uv(self, normal):
        diffuse = max(0.0, normal.dot(self.light_dir))
        intensity = min(1.0, self.ambient + diffuse * (1.0 - self.ambient))
        return (intensity * (self.shade_levels - 1) / self.shade_levels, 0.5)

    def on_draw(self):
        self.light_dir = self.light.direction
        self.shaded(False)
        super().on_draw()
