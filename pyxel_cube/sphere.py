from pyxel.cube import Mat4, Node, Vec3


class Sphere(Node):
    """
    自転する球

    形と描画方法の組み合わせごとのノード nodes[形][描画方法] をすべて子として持ち、
    選択中のものだけを表示する。位置と回転は親であるこのノードが持つので、
    形や描画方法を切り替えても変わらない。
    """

    def __init__(self, position, radius, nodes):
        super().__init__()
        self.position = position
        self.radius = radius
        self.ry = 0
        self.nodes = nodes
        for mode_nodes in nodes:
            for node in mode_nodes:
                self.add_child(node)

    def select_node(self, geometry_index, mode_index):
        selected = self.nodes[geometry_index][mode_index]
        for mode_nodes in self.nodes:
            for node in mode_nodes:
                node.visible = node is selected

    def on_update(self):
        # Z軸の向きが移植元と逆なので、Y軸回転の符号も逆になる
        self.ry += 1
        self.transform = (
            Mat4.from_translation(self.position)
            .rotate_y(-self.ry)
            .scale_by(Vec3.ONE * self.radius)
        )
