import math

import pyxel
from palette import MAX_STEP
from pyxel.cube import Vec3
from smooth_node import SmoothNode

LIGHT_MAP_SIZE = 128


class PhongLightMap:
    """
    あらゆる法線の明るさ（diffuse + specular）を計算しておくテクスチャ

    平行光源なので、明るさは物体の位置によらず、法線の向きだけで決まる。
    そのため、同じ質感の物体はすべて1枚のライトマップを共有できる。

    specular は、光が正面から当たるところでの、diffuse に上乗せする明るさ。
    """

    def __init__(self, light, ambient, diffuse, specular, shininess):
        self.light = light
        self.ambient = ambient
        self.diffuse = diffuse
        self.shininess = shininess
        # 正面では、diffuse だけの明るさから最大の明るさまで 1 - (ambient + diffuse) 残る
        self.highlight_strength = specular / (1.0 - ambient - diffuse)

        self.image = pyxel.Image(LIGHT_MAP_SIZE, LIGHT_MAP_SIZE)
        self.normals = self.create_normals()
        self.light_dir = None  # ライトマップを計算したときの光源の方向

    # -----------------------------
    # 法線 → 光強度（0〜1）
    # -----------------------------
    def phong_intensity(self, nx, ny, nz, light, half):
        """
        light は光源の方向、half は光源と視線のちょうど中間の方向。
        視線方向は V = (0, 0, 1)（手前向き）とみなす
        """
        diff = nx * light[0] + ny * light[1] + nz * light[2]
        if diff <= 0:
            return self.ambient
        intensity = self.ambient + diff * self.diffuse

        # 法線が half と一致するところで、光が視線の方向に反射する。
        # 法線が half から角度 a だけずれると、反射光は 2a ずれるので、cos(2a) を使う。
        # 法線のずれだけで決まるので、光源がどの方向にあっても、
        # 球面上では同じ大きさの円いハイライトになる
        cos = nx * half[0] + ny * half[1] + nz * half[2]
        cos = 2 * cos * cos - 1
        if cos <= 0:
            return intensity
        spec = min(1.0, cos**self.shininess * self.highlight_strength)

        # 単純に足すと、diffuse が弱い横からの光ではハイライトも暗く小さくなるので、
        # 今の明るさから最大の明るさまでの、残りの割合として加える
        return intensity + (1.0 - intensity) * spec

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
        light = tuple(light_dir)
        half = tuple((light_dir + Vec3(0, 0, 1)).normalize())
        intensity = self.phong_intensity
        self.image.data_ptr()[:] = [
            int(intensity(nx, ny, nz, light, half) * MAX_STEP)
            for nx, ny, nz in self.normals
        ]


class PhongNode(SmoothNode):
    """
    Phong シェーディング

    法線を三角形内で補間し、ピクセルごとにライトマップから明るさを引く。
    法線の X, Y を UV として使う（MatCap と呼ばれる手法）。

    法線は、カメラの向きではなく、カメラからその頂点を見る向きを基準に測る。
    画面の中央にない球は斜めから見ることになるが、こうすると、どの球でも
    見た目の同じ位置に、同じ明るさとハイライトが付く。
    """

    def __init__(self, geometry, material, light_map):
        super().__init__(geometry, material, light_map.ambient + light_map.diffuse)
        self.light_map = light_map
        self.image = light_map.image

    def vertex_uv(self, point, normal):
        # 頂点からカメラに向かう方向を Z 軸、画面の右と上に近い方向を X 軸と Y 軸とする
        z_axis = -point.to_world(self.camera_mat).normalize()
        x_axis = Vec3(z_axis.z, 0, -z_axis.x).normalize()
        y_axis = z_axis.cross(x_axis)
        return (0.5 + normal.dot(x_axis) * 0.5, 0.5 - normal.dot(y_axis) * 0.5)

    def on_draw(self):
        self.light_map.update()
        # 頂点をローカル座標系からカメラ座標系に変換する行列
        self.camera_mat = self.world_transform.to_local(self.effective_camera.transform)
        super().on_draw()
