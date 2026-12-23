from pyxel.cube import Mat4, Node, Vec3


class Sphere(Node):
    """
    自転する球

    描画方法ごとのノードをすべて子として持ち、選択中のものだけを表示する。
    位置と回転は親であるこのノードが持つので、描画方法を切り替えても変わらない。
    """

    def __init__(self, position, radius, mode_nodes):
        super().__init__()
        self.position = position
        self.radius = radius
        self.ry = 0
        self.mode_nodes = mode_nodes
        for node in mode_nodes:
            self.add_child(node)

    def select_mode(self, index):
        for i, node in enumerate(self.mode_nodes):
            node.visible = i == index

    def on_update(self):
        # Z軸の向きが移植元と逆なので、Y軸回転の符号も逆になる
        self.ry += 1
        self.transform = (
            Mat4.from_translation(self.position)
            * Mat4.from_euler(Vec3(0, -self.ry, 0))
            * Mat4.from_scale(Vec3(self.radius, self.radius, self.radius))
        )
