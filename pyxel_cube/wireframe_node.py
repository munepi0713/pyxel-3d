from pyxel.cube import Mat4, Node


class WireframeNode(Node):
    """ワイヤーフレーム。クリッピングと投影は Pyxel Cube に任せる"""

    def __init__(self, geometry, color=7):
        super().__init__()
        self.lines = geometry.create_lines()
        self.color = color

    def on_draw(self):
        self.prim(Mat4.IDENTITY, self.lines, self.color)
