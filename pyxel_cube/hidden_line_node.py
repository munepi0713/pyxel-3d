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
        self, geometry, light, color_scheme, bg_color=0, ambient=0.25, wired=False
    ):
        super().__init__()
        self.triangles = geometry.create_triangles()
        self.lines = geometry.create_lines()
        self.lit_lines = LitLines(geometry, light, color_scheme, ambient)
        self.light = light
        self.color_scheme = color_scheme
        self.bg_color = bg_color
        self.ambient = ambient
        self.wired = wired
        self.has_faces = not wired

        # 面の色は1種類なので、色番号 0 の行だけを使う
        self.shading = Shading([0])

    def on_draw(self):
        if self.wired:
            self.draw_wired()
        else:
            self.draw_filled()

    def draw_filled(self):
        # Shading は面の明るさ（法線と光の内積）を 0〜7 の8段階に量子化する。
        # 各段階で使う色を、現在のパレットの階調に書き換える
        max_level = Shading.LEVEL_COUNT - 1
        for level in range(Shading.LEVEL_COUNT):
            intensity = self.ambient + level / max_level * (1.0 - self.ambient)
            self.shading[0, level] = self.color_scheme.face_colors(intensity)

        # Shading.direction は「光が進む向き」をワールド座標で指定する
        camera_transform = self.effective_camera.transform
        self.shading.direction = -self.light.direction.to_world_dir(camera_transform)

        self.prim(Mat4.IDENTITY, self.triangles, 0)

        # 輪郭線を描く（陰線はZバッファで隠れる）
        self.depth_offset(LINE_DEPTH_OFFSET)
        self.prim(Mat4.IDENTITY, self.lines, self.bg_color)

    def draw_wired(self):
        # 背景色の面でZバッファを埋めてから、陰線、手前の線の順に描く
        self.shaded(False)
        self.prim(Mat4.IDENTITY, self.triangles, self.bg_color)

        self.depth_test(False)
        self.depth_write(False)
        self.prim(Mat4.IDENTITY, self.lines, self.color_scheme.palette.hidden_color)

        self.depth_test(True)
        self.depth_offset(LINE_DEPTH_OFFSET)
        self.lit_lines.draw(self)
