from pyxel.cube import Mat4, Node, Vec3


class Sphere(Node):
    """
    自転する球

    形と描画方法の組み合わせごとのノード nodes[形][描画方法] をすべて子として持ち、
    選択中のものだけを表示する。面の境界線のノード borders[形] も同じように持つ。
    位置と回転は親であるこのノードが持つので、形や描画方法を切り替えても変わらない。
    """

    def __init__(self, position, radius, nodes, borders):
        super().__init__()
        self.position = position
        self.radius = radius
        self.ry = 0
        self.nodes = nodes
        self.borders = borders
        for mode_nodes in nodes:
            for node in mode_nodes:
                self.add_child(node)
        for border in borders:
            self.add_child(border)

    def select_node(self, geometry_index, mode_index, border_visible):
        selected = self.nodes[geometry_index][mode_index]
        for mode_nodes in self.nodes:
            for node in mode_nodes:
                node.visible = node is selected
        for i, border in enumerate(self.borders):
            border.visible = border_visible and i == geometry_index

    def on_update(self):
        # Z軸の向きが移植元と逆なので、Y軸回転の符号も逆になる
        self.ry += 1
        self.transform = (
            Mat4.from_translation(self.position)
            .rotate_y(-self.ry)
            .scale_by(Vec3.ONE * self.radius)
        )


class Satellite(Sphere):
    """別の球のまわりを回り続ける球"""

    def __init__(self, orbit, orbit_radius, orbit_speed, radius, nodes, borders):
        super().__init__(Vec3.ZERO, radius, nodes, borders)
        self.orbit = orbit  # 軌道面の位置と傾きを表す行列
        self.orbit_radius = orbit_radius
        self.orbit_speed = orbit_speed  # 度/フレーム
        self.orbit_angle = 0

    def on_update(self):
        # 軌道面の上で手前にある点を、軌道面の軸のまわりに回す
        self.orbit_angle = (self.orbit_angle - self.orbit_speed) % 360
        start = Vec3(0, 0, self.orbit_radius)
        self.position = start.to_world(self.orbit.rotate_y(self.orbit_angle))
        super().on_update()
