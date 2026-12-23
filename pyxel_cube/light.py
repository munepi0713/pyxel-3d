import math

from pyxel.cube import Vec3

# 光が当たらないところの明るさ（Phong 以外の描画方法で共通）
AMBIENT = 0.25


def lambert(normal, light_dir):
    """法線と光源の方向から、拡散光の明るさ（AMBIENT〜1）を求める"""
    diffuse = max(0.0, normal.dot(light_dir))
    return min(1.0, AMBIENT + diffuse * (1.0 - AMBIENT))


class Light:
    """
    すべての描画方法で共有する平行光源

    位置は持たず、光源のある方向だけを、画面中央（手前）から見た
    左右の角度 yaw と上下の角度 pitch（度）で表す。
    方向はカメラ座標系（右 +X、上 +Y、手前 +Z）で、カメラに固定されている。
    """

    def __init__(self, direction):
        x, y, z = direction
        self.yaw = math.degrees(math.atan2(x, z))
        self.pitch = math.degrees(math.atan2(y, math.hypot(x, z)))

    def rotate(self, yaw, pitch):
        # 左右は1周でき、上下は真上・真下で止まる
        self.yaw = (self.yaw + yaw + 180) % 360 - 180
        self.pitch = max(-90, min(90, self.pitch + pitch))

    @property
    def direction(self):
        """光源のある方向（単位ベクトル）"""
        yaw = math.radians(self.yaw)
        pitch = math.radians(self.pitch)
        return Vec3(
            math.sin(yaw) * math.cos(pitch),
            math.sin(pitch),
            math.cos(yaw) * math.cos(pitch),
        )
