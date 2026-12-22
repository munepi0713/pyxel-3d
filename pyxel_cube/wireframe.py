import math
import time

import pyxel
from pyxel.cube import Camera, Mat4, Node, Vec3

from geometry import Geometry, generate_icosphere_mesh
from phong_node import PhongNode
# from geometry import generate_sphere_mesh_with_faces
# from wireframe_node import WireframeNode
# from hidden_line_node import HiddenLineNode
# from gouraud_node import GouraudNode

FPS = 30

SCREEN_SIZE = 512

# 移植元の投影倍率（距離 1 にある長さ 1 の物体が 300 ピクセルになる）
PROJECTION_SCALE = 300


class Wireframe:
    def __init__(self):
        pyxel.init(SCREEN_SIZE, SCREEN_SIZE, title="Wireframe (Pyxel Cube)", fps=FPS)
        pyxel.load("my_resource.pyxres")

        # geometry = Geometry(*generate_sphere_mesh_with_faces(lat_steps=8, lon_steps=16))
        geometry = Geometry(*generate_icosphere_mesh(subdivisions=2, radius=1.0))

        # self.sphere = WireframeNode(geometry, color=7)
        # self.sphere = HiddenLineNode(
        #     geometry,
        #     bg_color=0,
        #     light_dir=(1, -1, 1),
        #     shade_levels=5,
        #     base_color=7,
        #     shade=True,
        #     # wired=True,
        # )
        # self.sphere = GouraudNode(geometry, light_dir=(1, -1, 1))
        self.sphere = PhongNode(
            geometry,
            light_dir=(1, 1, 3),
            ambient=0.25,
            diffuse=0.75,
            specular=0.6,
            shininess=4,
            shade_levels=32,
            dithering=True,
        )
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

    def update(self):
        # 処理測定開始
        self.measure_start = time.time()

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

        pyxel.text(5, 5, f"FPS {self.current_fps}", 7)
        pyxel.text(5, 15, f"UTIL {util_percent}%", 7)
        pyxel.rect(5, 25, util_percent, 5, 8)  # 簡易バーグラフ


Wireframe()
