from lit_lines import LitLines
from pyxel.cube import Node


class WireframeNode(Node):
    """
    ワイヤーフレーム

    - クリッピングと投影は Pyxel Cube に任せる
    - 線の明るさは、その場所の光の当たり方で決める
    """

    has_faces = False

    def __init__(self, geometry, light, color_scheme, ambient=0.25):
        super().__init__()
        self.lines = LitLines(geometry, light, color_scheme, ambient)

    def on_draw(self):
        self.lines.draw(self)
