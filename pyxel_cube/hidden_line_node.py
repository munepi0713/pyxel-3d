from pyxel.cube import Mat4
from wireframe_node import WireframeNode

# 面と同じ位置にある線が面に埋もれないよう、線の深度だけ手前にずらす量
LINE_DEPTH_OFFSET = -0.1


class HiddenLineNode(WireframeNode):
    """
    陰線消去（陰線は暗く表示する）

    背景色の面でZバッファを埋めてから、陰線、手前の線の順に描く。
    """

    def __init__(self, geometry, light, material):
        super().__init__(geometry, light, material)
        self.triangles = geometry.create_triangles()
        self.hidden_lines = geometry.create_lines()

    def on_draw(self):
        self.prim(Mat4.IDENTITY, self.triangles, 0)

        self.depth_test(False)
        self.depth_write(False)
        hidden_color = self.material.color_scheme.palette.hidden_color
        self.prim(Mat4.IDENTITY, self.hidden_lines, hidden_color)

        # 手前の線はワイヤーフレームと同じ（奥の線はZバッファで隠れる）
        self.depth_test(True)
        self.depth_offset(LINE_DEPTH_OFFSET)
        super().on_draw()
