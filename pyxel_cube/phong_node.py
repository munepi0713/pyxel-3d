import math

import pyxel
from smooth_node import SmoothNode

LIGHT_MAP_SIZE = 128


class PhongLightMap:
    """
    あらゆる法線の明るさ（diffuse + specular）を計算しておくテクスチャ

    平行光源なので、明るさは物体の位置によらず、法線の向きだけで決まる。
    そのため、同じ質感の物体はすべて1枚のライトマップを共有できる。
    """

    def __init__(
        self,
        light,
        max_step,
        ambient=0.2,
        diffuse=0.8,
        specular=0.4,
        shininess=32,
    ):
        self.light = light
        self.max_step = max_step
        self.ambient = ambient
        self.diffuse = diffuse
        self.specular = specular
        self.shininess = shininess

        self.image = pyxel.Image(LIGHT_MAP_SIZE, LIGHT_MAP_SIZE)
        self.normals = self.create_normals()
        self.light_dir = None  # ライトマップを計算したときの光源の方向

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

    def create_normals(self):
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

    def update(self):
        """光源の方向が変わったときだけ、(法線X, 法線Y) → 明るさの番号 を計算し直す"""
        light_dir = self.light.direction
        if light_dir == self.light_dir:
            return
        self.light_dir = light_dir

        # 毎フレーム計算し直せるように、画像のメモリへまとめて書き込む
        lx, ly, lz = light_dir
        max_step = self.max_step
        intensity = self.phong_intensity
        self.image.data_ptr()[:] = [
            int(intensity(nx, ny, nz, lx, ly, lz) * max_step)
            for nx, ny, nz in self.normals
        ]


class PhongNode(SmoothNode):
    """
    Phong シェーディング

    法線を三角形内で補間し、ピクセルごとにライトマップから明るさを引く。
    法線の X, Y をそのまま UV として使う（MatCap と呼ばれる手法）。
    """

    def __init__(self, geometry, color_scheme, light_map):
        super().__init__(geometry, color_scheme)
        self.light_map = light_map
        self.image = light_map.image

    def normal_to_uv(self, normal):
        return (0.5 + normal.x * 0.5, 0.5 - normal.y * 0.5)

    def on_draw(self):
        self.light_map.update()
        super().on_draw()
