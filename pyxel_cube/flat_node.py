from hidden_line_node import LINE_DEPTH_OFFSET
from light import AMBIENT
from pyxel.cube import Mat4, Node, Shading


class FlatNode(Node):
    """
    フラットシェーディング

    - 陰線・陰面の消去は Pyxel Cube のZバッファが行う（面のソートは不要）
    - 面ごとの明るさ計算は Pyxel Cube の Shading が行う
    """

    def __init__(self, geometry, light, color_scheme):
        super().__init__()
        self.light = light
        self.color_scheme = color_scheme
        self.triangles = geometry.create_triangles()
        self.outlines = geometry.create_lines()

        # 面の色は1種類なので、色番号 0 の行だけを使う
        self.shading = Shading([0])

    def on_draw(self):
        # Shading は面の明るさ（法線と光の内積）を 0〜7 の8段階に量子化する。
        # 各段階で使う色を、現在のパレットの階調に書き換える
        max_level = Shading.LEVEL_COUNT - 1
        for level in range(Shading.LEVEL_COUNT):
            intensity = AMBIENT + level / max_level * (1.0 - AMBIENT)
            self.shading[0, level] = self.color_scheme.face_colors(intensity)

        # Shading.direction は「光が進む向き」をワールド座標で指定する
        camera_transform = self.effective_camera.transform
        self.shading.direction = -self.light.direction.to_world_dir(camera_transform)

        self.prim(Mat4.IDENTITY, self.triangles, 0)

        # 輪郭線を背景色で描く
        self.depth_offset(LINE_DEPTH_OFFSET)
        self.prim(Mat4.IDENTITY, self.outlines, 0)
