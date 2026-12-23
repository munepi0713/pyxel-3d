import math

import pyxel
from pyxel.cube import Shading
from smooth_node import SmoothNode

LIGHT_MAP_SIZE = 128


class PhongNode(SmoothNode):
    """
    Phong シェーディング

    - 法線を三角形内で補間し、ピクセルごとに diffuse + specular を求める
    - 平行光源なので、明るさは法線の向きだけで決まる。そこで、あらゆる法線の
      明るさを計算してテクスチャ（ライトマップ）にしておき、法線の X, Y を
      そのまま UV として使う（MatCap と呼ばれる手法）
    - ライトマップは、光源の方向が変わったときだけ計算し直す
    """

    def __init__(
        self,
        geometry,
        light,
        ambient=0.2,
        diffuse=0.8,
        specular=0.4,
        shininess=32,
        shade_levels=16,
        dithering=False,
    ):
        super().__init__(geometry)
        self.light = light
        self.ambient = ambient
        self.diffuse = diffuse
        self.specular = specular
        self.shininess = shininess
        self.shade_levels = shade_levels
        self.dithering = dithering

        self.image = pyxel.Image(LIGHT_MAP_SIZE, LIGHT_MAP_SIZE)
        self.map_normals = self.create_map_normals()
        self.map_light_dir = None  # ライトマップを計算したときの光源の方向
        if dithering:
            self.shading = self.create_dither_table()

    # -----------------------------
    # 法線 → 光強度（0〜1）
    # -----------------------------
    def phong_intensity(self, nx, ny, nz, lx, ly, lz):
        diff = nx * lx + ny * ly + nz * lz
        if diff <= 0:
            return self.ambient

        # 反射ベクトル R = 2(N·L)N - L と視線方向 V の内積。
        # カメラ座標系では V = (0, 0, 1)（手前向き）とみなせるので、R の Z だけでよい。
        # 移植元は V が画面の奥向きになっていたため、ハイライトの位置が異なる
        reflect_z = 2 * diff * nz - lz
        spec = max(0.0, reflect_z) ** self.shininess * self.specular

        return min(1.0, self.ambient + diff * self.diffuse + spec)

    # -----------------------------
    # ライトマップ: (法線X, 法線Y) → 色
    # -----------------------------
    def create_map_normals(self):
        """ライトマップの各ピクセルに対応する法線を求める"""
        size = LIGHT_MAP_SIZE
        normals = []
        for y in range(size):
            for x in range(size):
                nx = (x + 0.5) / size * 2.0 - 1.0
                ny = 1.0 - (y + 0.5) / size * 2.0
                # 単位円の外側は、円周上の法線にする
                r = max(1.0, math.hypot(nx, ny))
                nx /= r
                ny /= r
                nz = math.sqrt(max(0.0, 1.0 - nx * nx - ny * ny))
                normals.append((nx, ny, nz))
        return normals

    def update_light_map(self):
        light_dir = self.light.direction
        if light_dir == self.map_light_dir:
            return
        self.map_light_dir = light_dir

        # ディザリング時は、色番号の代わりに 0.5 階調刻みの番号を入れる
        scale = self.shade_levels - 1
        offset = 0.0
        if self.dithering:
            scale *= 2
            offset = 0.5

        # 毎フレーム計算し直せるように、画像のメモリへまとめて書き込む
        lx, ly, lz = light_dir
        intensity = self.phong_intensity
        self.image.data_ptr()[:] = [
            int(intensity(nx, ny, nz, lx, ly, lz) * scale + offset)
            for nx, ny, nz in self.map_normals
        ]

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
        self.update_light_map()
        self.shaded(self.dithering)
        super().on_draw()
