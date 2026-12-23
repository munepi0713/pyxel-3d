from lit_lines import LitLines
from pyxel.cube import Node


class WireframeNode(Node):
    """
    ワイヤーフレーム

    - クリッピングと投影は Pyxel Cube に任せる
    - 線の明るさは、その場所の光の当たり方で決める
    """

    def __init__(self, geometry, light, ambient=0.25, shade_levels=32):
        super().__init__()
        self.lines = LitLines(geometry, light, ambient, shade_levels)

    def on_draw(self):
        self.lines.draw(self)
