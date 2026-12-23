from pyxel.cube import Mat4, Node

# 面と同じ位置にある線が面に埋もれないよう、線の深度だけ手前にずらす量
LINE_DEPTH_OFFSET = -0.1


class BorderNode(Node):
    """三角形の境界線を背景色で描く。面を塗る描画方法に重ねて使う"""

    def __init__(self, geometry):
        super().__init__()
        self.lines = geometry.create_lines()

    def on_draw(self):
        self.depth_offset(LINE_DEPTH_OFFSET)
        self.prim(Mat4.IDENTITY, self.lines, 0)
