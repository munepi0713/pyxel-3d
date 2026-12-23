import math

import pyxel
from pyxel.cube import Mat4, Node, Shading

# 面と同じ位置にある線が面に埋もれないよう、線の深度だけ手前にずらす量
LINE_DEPTH_OFFSET = -0.1


class HiddenLineNode(Node):
    """
    陰線消去 + フラットシェーディング

    - 陰線・陰面の消去は Pyxel Cube のZバッファが行う（面のソートは不要）
    - 面ごとの明るさ計算は Pyxel Cube の Shading が行う

    light は shade=True のときだけ使う
    """

    def __init__(
        self,
        geometry,
        light,
        bg_color=0,
        shade_levels=5,
        base_color=7,
        shade=False,
        wired=False,
    ):
        super().__init__()
        self.triangles = geometry.create_triangles()
        self.lines = geometry.create_lines()
        self.bg_color = bg_color
        self.light = light
        self.base_color = base_color
        self.shade = shade
        self.wired = wired

        # Shading は面の明るさ（法線と光の内積）を 0〜7 の8段階に量子化する。
        # 各段階で使う色を、自前の階調に書き換える（最も明るい面が base_color）。
        # 移植元は光が当たる面ほど暗くなっていたので、明暗を逆にしている
        self.shading = Shading(pyxel.colors)
        max_level = Shading.LEVEL_COUNT - 1
        for level in range(Shading.LEVEL_COUNT):
            intensity = math.sqrt(level / max_level)
            color = max(0, base_color - shade_levels + int(intensity * shade_levels))
            self.shading[base_color, level] = (color, color)

    def on_draw(self):
        if self.wired:
            self.draw_wired()
        else:
            self.draw_filled()

    def draw_filled(self):
        # Shading.direction は「光が進む向き」をワールド座標で指定する
        camera_transform = self.effective_camera.transform
        self.shading.direction = -self.light.direction.to_world_dir(camera_transform)

        self.shaded(self.shade)
        self.prim(Mat4.IDENTITY, self.triangles, self.base_color)

        # 輪郭線を描く（陰線はZバッファで隠れる）
        self.depth_offset(LINE_DEPTH_OFFSET)
        self.prim(Mat4.IDENTITY, self.lines, self.bg_color)

    def draw_wired(self):
        # 背景色の面でZバッファを埋めてから、陰線、手前の線の順に描く
        self.shaded(False)
        self.prim(Mat4.IDENTITY, self.triangles, self.bg_color)

        self.depth_test(False)
        self.depth_write(False)
        self.prim(Mat4.IDENTITY, self.lines, 1)

        self.depth_test(True)
        self.depth_offset(LINE_DEPTH_OFFSET)
        self.prim(Mat4.IDENTITY, self.lines, 7)
