import pyxel
from pyxel.cube import Vec3
from smooth_node import SmoothNode


class GouraudNode(SmoothNode):
    """
    Gouraud シェーディング

    - 頂点ごとに明るさを計算し、三角形内で補間する
    - テクスチャは横方向に色 0, 1, 2, ... を並べただけの表で、U が明るさになる

    light_dir は光源のある方向（カメラ座標系: 右 +X、上 +Y、手前 +Z）
    """

    def __init__(self, geometry, light_dir=(1, -1, 1), ambient=0.2, shade_levels=8):
        super().__init__(geometry)
        self.light_dir = Vec3(*light_dir).normalize()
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
        self.shaded(False)
        super().on_draw()
