import pyxel
from lit_lines import LitLines
from pyxel.cube import Mat4, Node, Shading

# 面と同じ位置にある線が面に埋もれないよう、線の深度だけ手前にずらす量
LINE_DEPTH_OFFSET = -0.1


class HiddenLineNode(Node):
    """
    陰線消去 + フラットシェーディング

    - 陰線・陰面の消去は Pyxel Cube のZバッファが行う（面のソートは不要）
    - 面ごとの明るさ計算は Pyxel Cube の Shading が行う
    - wired=True のときは面を塗らず、線の明るさを光の当たり方で決める
    """

    def __init__(
        self,
        geometry,
        light,
        bg_color=0,
        ambient=0.25,
        shade_levels=32,
        base_color=31,
        hidden_color=4,
        shade=False,
        wired=False,
    ):
        super().__init__()
        self.triangles = geometry.create_triangles()
        self.lines = geometry.create_lines()
        self.lit_lines = LitLines(geometry, light, ambient, shade_levels)
        self.light = light
        self.bg_color = bg_color
        self.base_color = base_color
        self.hidden_color = hidden_color
        self.shade = shade
        self.wired = wired

        # Shading は面の明るさ（法線と光の内積）を 0〜7 の8段階に量子化する。
        # 各段階で使う色を、他の描画方法と同じ明るさの階調に書き換える
        self.shading = Shading(pyxel.colors)
        max_level = Shading.LEVEL_COUNT - 1
        for level in range(Shading.LEVEL_COUNT):
            intensity = ambient + level / max_level * (1.0 - ambient)
            color = int(intensity * (shade_levels - 1))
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
        self.prim(Mat4.IDENTITY, self.lines, self.hidden_color)

        self.depth_test(True)
        self.depth_offset(LINE_DEPTH_OFFSET)
        self.lit_lines.draw(self)
