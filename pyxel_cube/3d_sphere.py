import math
import time

import pyxel
from pyxel.cube import Camera, Mat4, Node, Vec3

from geometry import Geometry, generate_icosphere_mesh
from gouraud_node import GouraudNode
from hidden_line_node import HiddenLineNode
from light import Light
from phong_node import PhongNode
from smooth_node import SmoothNode
from wireframe_node import WireframeNode
# from geometry import generate_sphere_mesh_with_faces

FPS = 30

SCREEN_SIZE = 512

# 矢印キーで光源を動かす速さ（度/フレーム）
LIGHT_SPEED = 3

# 移植元の投影倍率（距離 1 にある長さ 1 の物体が 300 ピクセルになる）
PROJECTION_SCALE = 300


class App:
    def __init__(self):
        pyxel.init(SCREEN_SIZE, SCREEN_SIZE, title="3D Sphere (Pyxel Cube)", fps=FPS)
        pyxel.load("my_resource.pyxres")

        # geometry = Geometry(*generate_sphere_mesh_with_faces(lat_steps=8, lon_steps=16))
        geometry = Geometry(*generate_icosphere_mesh(subdivisions=2, radius=1.0))

        # 光源は1つだけ作り、すべての描画方法で共有する
        self.light = Light(direction=(1, 1, 3))

        # 描画方法の一覧: (切り替えキー, 表示名, 描画ノード)
        self.modes = [
            (pyxel.KEY_1, "1: Wireframe", WireframeNode(geometry, self.light)),
            (
                pyxel.KEY_2,
                "2: Hidden line",
                HiddenLineNode(geometry, self.light, bg_color=0, wired=True),
            ),
            (
                pyxel.KEY_3,
                "3: Flat shading",
                HiddenLineNode(geometry, self.light, bg_color=0, shade=True),
            ),
            (
                pyxel.KEY_4,
                "4: Gouraud shading",
                GouraudNode(geometry, self.light, ambient=0.25, shade_levels=32),
            ),
            (
                pyxel.KEY_5,
                "5: Phong shading",
                PhongNode(
                    geometry,
                    self.light,
                    ambient=0.25,
                    diffuse=0.75,
                    specular=0.6,
                    shininess=4,
                    shade_levels=32,
                ),
            ),
        ]

        # 描画ノードをすべて球の子にしておき、選択中のものだけを表示する。
        # 回転は親の球に持たせるので、切り替えても向きは変わらない
        self.sphere = Node()
        for _, _, node in self.modes:
            self.sphere.add_child(node)
        self.select_mode(len(self.modes) - 1)
        self.set_dithering(True)
        self.sphere_ry = 0

        # Pyxel Cube は右手座標系（カメラの正面が -Z）なので、
        # 移植元で z=-3 に置いていたカメラは z=+3 に置く
        self.scene = Node()
        self.scene.camera = Camera()
        self.scene.camera.transform = Mat4.look_at(Vec3(0, 0, 3), Vec3.ZERO)
        self.scene.camera.fov = math.degrees(
            2 * math.atan(SCREEN_SIZE / 2 / PROJECTION_SCALE)
        )
        self.scene.camera.clear_color = 0
        self.scene.add_child(self.sphere)

        self.last_time = time.time()
        self.frame_counter = 0
        self.current_fps = 0
        self.target_frame_time = 1.0 / FPS
        self.measure_start = 0.0

        pyxel.run(self.update, self.draw)

    def select_mode(self, index):
        self.mode_index = index
        for i, (_, _, node) in enumerate(self.modes):
            node.visible = i == index

    def set_dithering(self, dithering):
        self.dithering = dithering
        for _, _, node in self.modes:
            if isinstance(node, SmoothNode):
                node.set_dithering(dithering)

    def update(self):
        # 処理測定開始
        self.measure_start = time.time()

        # 数字キーで描画方法を切り替える
        for i, (key, _, _) in enumerate(self.modes):
            if pyxel.btnp(key):
                self.select_mode(i)

        # D キーでディザリングを切り替える
        if pyxel.btnp(pyxel.KEY_D):
            self.set_dithering(not self.dithering)

        # 矢印キーで光源を動かす
        yaw = pyxel.btn(pyxel.KEY_RIGHT) - pyxel.btn(pyxel.KEY_LEFT)
        pitch = pyxel.btn(pyxel.KEY_UP) - pyxel.btn(pyxel.KEY_DOWN)
        self.light.rotate(yaw * LIGHT_SPEED, pitch * LIGHT_SPEED)

        # Update処理（Z軸の向きが移植元と逆なので、Y軸回転の符号も逆になる）
        self.sphere_ry += 1
        self.sphere.transform = Mat4.from_euler(
            Vec3(0, -self.sphere_ry, 0)
        ) * Mat4.from_scale(Vec3(1.2, 1.2, 1.2))
        self.scene.update()

        # FPS 計測
        now = time.time()
        self.frame_counter += 1
        if now - self.last_time >= 1.0:
            self.current_fps = self.frame_counter
            self.frame_counter = 0
            self.last_time = now

    def draw(self):
        # Draw処理（画面とZバッファのクリアも Pyxel Cube が行う）
        self.scene.draw(0, 0, pyxel.width, pyxel.height)

        # Utilization%の計算
        frame_compute_time = time.time() - self.measure_start
        util_percent = int(min(1.0, frame_compute_time / self.target_frame_time) * 100)

        pyxel.text(5, 5, f"FPS {self.current_fps}", 14)
        pyxel.text(5, 15, f"UTIL {util_percent}%", 14)
        pyxel.rect(5, 25, util_percent, 5, 14)  # 簡易バーグラフ

        # 描画方法の一覧（選択中のものを明るく表示する）
        for i, (_, label, _) in enumerate(self.modes):
            color = 31 if i == self.mode_index else 14
            pyxel.text(5, 40 + i * 10, label, color)

        # 光源の方向（正の値が右・上）
        light = f"Arrows: Light ({self.light.yaw:.0f}, {self.light.pitch:.0f})"
        pyxel.text(5, 100, light, 14)

        dithering = "ON" if self.dithering else "OFF"
        pyxel.text(5, 110, f"D: Dithering {dithering}", 14)


App()
