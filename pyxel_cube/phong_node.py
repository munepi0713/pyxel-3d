import math

import pyxel
from pyxel.cube import Shading, Vec3
from smooth_node import SmoothNode

LIGHT_MAP_SIZE = 256


class PhongNode(SmoothNode):
    """
    Phong シェーディング

    - 法線を三角形内で補間し、ピクセルごとに diffuse + specular を求める
    - 光源がカメラに固定されているので、明るさは法線の向きだけで決まる。
      そこで、あらゆる法線の明るさを最初に計算してテクスチャ（ライトマップ）に
      しておき、法線の X, Y をそのまま UV として使う（MatCap と呼ばれる手法）

    light_dir は光源のある方向（カメラ座標系: 右 +X、上 +Y、手前 +Z）
    """

    def __init__(
        self,
        geometry,
        light_dir=(1, -1, 1),
        ambient=0.2,
        diffuse=0.8,
        specular=0.4,
        shininess=32,
        shade_levels=16,
        dithering=False,
    ):
        super().__init__(geometry)
        self.light_dir = Vec3(*light_dir).normalize()
        self.ambient = ambient
        self.diffuse = diffuse
        self.specular = specular
        self.shininess = shininess
        self.shade_levels = shade_levels
        self.dithering = dithering

        self.image = self.create_light_map()
        if dithering:
            self.shading = self.create_dither_table()

    # -----------------------------
    # 法線 → 光強度（0〜1）
    # -----------------------------
    def phong_intensity(self, normal):
        diff = normal.dot(self.light_dir)
        if diff <= 0:
            return self.ambient

        # 反射ベクトル R = 2(N·L)N - L と視線方向 V の内積。
        # カメラ座標系では V = (0, 0, 1)（手前向き）とみなせるので、R の Z だけでよい。
        # 移植元は V が画面の奥向きになっていたため、ハイライトの位置が異なる
        reflect_z = 2 * diff * normal.z - self.light_dir.z
        spec = max(0.0, reflect_z) ** self.shininess * self.specular

        return min(1.0, self.ambient + diff * self.diffuse + spec)

    # -----------------------------
    # ライトマップ: (法線X, 法線Y) → 色
    # -----------------------------
    def create_light_map(self):
        size = LIGHT_MAP_SIZE
        image = pyxel.Image(size, size)
        for y in range(size):
            ny = 1.0 - (y + 0.5) / size * 2.0
            for x in range(size):
                nx = (x + 0.5) / size * 2.0 - 1.0
                # 単位円の外側は normalize によって円周上の値になる
                nz = math.sqrt(max(0.0, 1.0 - nx * nx - ny * ny))
                c = self.phong_intensity(Vec3(nx, ny, nz).normalize())
                v = c * (self.shade_levels - 1)
                # ディザリング時は、色番号の代わりに 0.5 階調刻みの番号を入れる
                image.pset(x, y, int(v * 2 + 0.5) if self.dithering else int(v))
        return image

    # -----------------------------
    # ディザリング表: 0.5 階調刻みの番号 → 市松模様にする2色
    # -----------------------------
    def create_dither_table(self):
        # Shading は「テクスチャの色番号 × 面の明るさ」から2色の組を引く表なので、
        # 面の明るさによらず同じ2色を返すようにすれば、ディザリングだけに使える
        count = self.shade_levels * 2 - 1
        shading = Shading([0] * count)
        for i in range(count):
            for level in range(Shading.LEVEL_COUNT):
                shading[i, level] = (i // 2, (i + 1) // 2)
        return shading

    def normal_to_uv(self, normal):
        return (0.5 + normal.x * 0.5, 0.5 - normal.y * 0.5)

    def on_draw(self):
        self.shaded(self.dithering)
        super().on_draw()
