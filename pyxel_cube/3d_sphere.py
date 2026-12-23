import time

import pyxel
from border_node import BorderNode
from color_scheme import ColorScheme
from compositor import Compositor
from flat_node import FlatNode
from geometry import (
    Geometry,
    generate_icosphere_mesh,
    generate_sphere_mesh_with_faces,
)
from gouraud_node import GouraudNode
from hidden_line_node import HiddenLineNode
from light import Light
from option import Option
from palette import Palette, create_extended_palette
from phong_node import PhongLightMap, PhongNode
from pyxel.cube import Camera, Mat4, Node, Vec3
from sphere import Satellite, Sphere
from wireframe_node import WireframeNode

FPS = 30

SCREEN_SIZE = 512

# 矢印キーで光源を動かす速さ（度/フレーム）
LIGHT_SPEED = 3

# 球の半径と位置。奥の球はカメラからの距離が2倍なので、半分の大きさに見える。
# 手前の球の輪郭と重なる方向にずらして、半分ほどが隠れるようにしている
SPHERE_RADIUS = 1.2
FRONT_POSITION = Vec3(0, 0, 0)
BACK_POSITION = Vec3(2, 1.05, -4.5)

# 手前の球のまわりを回る衛星。直径は手前の球の3分の1で、6秒で1周する。
# 軌道は斜めに傾けていて、手前の球の前では下、後ろでは上を通る
SATELLITE_RADIUS = SPHERE_RADIUS / 3
ORBIT_RADIUS = 1.75
ORBIT_SPEED = 2
ORBIT = Mat4.from_translation(FRONT_POSITION).rotate_z(15).rotate_x(25)

# 球の色（手前、奥、衛星の順）
# - RGB 3 Extended パレットでは RGB 値で指定する
# - Pyxel 16 Extended パレットでは Pyxel 標準の色番号で指定する
RGB_3_EXTENDED_COLORS = (0x3366FF, 0xFF3333, 0x33CC33)
PYXEL_16_EXTENDED_COLORS = (pyxel.COLOR_CYAN, pyxel.COLOR_RED, pyxel.COLOR_LIME)

# 手前の球の不透明度の一覧。半透明の表現は2種類ある
# - 網目: Pyxel Cube の機能。この割合のピクセルだけを 4x4 の規則的な模様で
#   残して描くので、残りのすき間から奥が透けて見える
# - 混合: 手前と奥の色を、この割合で混ぜる（compositor.py）
OPACITIES = [0.25, 0.5, 0.75, 1.0]

# 描画方法の一覧: (表示名, 面を塗るかどうか)
MODES = [
    ("Wireframe", False),
    ("Hidden line", False),
    ("Flat", True),
    ("Gouraud", True),
    ("Phong", True),
]

# ディザリングの一覧: (表示名, 種類)
DITHERINGS = [
    ("OFF", ColorScheme.DITHER_OFF),
    ("Checker", ColorScheme.DITHER_CHECKER),
    ("Bayer 4x4", ColorScheme.DITHER_BAYER),
]

OFF_ON = [("OFF", False), ("ON", True)]

# カメラの視野角（度）と、原点からの距離。
# 移植元は約 81 度・距離 3 だが、画面の端に来た衛星がゆがんで見えるので、
# 視野角を狭め、手前の球が同じ大きさに見える距離までカメラを下げている
CAMERA_FOV = 57
CAMERA_DISTANCE = 4.5


class App:
    def __init__(self):
        pyxel.init(SCREEN_SIZE, SCREEN_SIZE, title="3D Sphere (Pyxel Cube)", fps=FPS)

        # リソースを読み込むとパレットも置き換わるので、その前後の色を保存しておく
        pyxel_colors = list(pyxel.colors)
        pyxel.load("my_resource.pyxres")
        gray_32 = list(pyxel.colors)
        gray_16 = [i * 0x111111 for i in range(16)]

        # 球の形の一覧: (表示名, 形状データ)
        geometries = [
            ("Icosphere", Geometry(*generate_icosphere_mesh(subdivisions=2))),
            (
                "UV sphere",
                Geometry(*generate_sphere_mesh_with_faces(lat_steps=8, lon_steps=16)),
            ),
        ]

        # 光源は1つだけ作り、すべての描画方法で共有する
        self.light = Light(direction=(1, 1, 3))

        # 球の3色と、背景・陰線・文字の色だけのパレット
        rgb_3 = Palette(
            "RGB 3", [0, *RGB_3_EXTENDED_COLORS, 0x333333, 0x999999, 0xFFFFFF], 4, 5, 6
        )
        # Pyxel 標準16色のパレット
        pyxel_16 = Palette("Pyxel 16", pyxel_colors, 1, 13, 7)

        # それぞれに、各色の明暗と、半透明で混ざった色を足したパレット
        opacities = [opacity for opacity in OPACITIES if opacity < 1]
        rgb_3_extended = create_extended_palette(
            "RGB 3 Extended", rgb_3, (1, 2, 3), opacities
        )
        pyxel_16_extended = create_extended_palette(
            "Pyxel 16 Extended", pyxel_16, PYXEL_16_EXTENDED_COLORS, opacities
        )

        palettes = [
            rgb_3_extended,
            pyxel_16_extended,
            Palette("Gray 32", gray_32, 4, 14, 31),
            Palette("Gray 16", gray_16, 2, 8, 15),
            pyxel_16,
        ]

        # パレットとディザリングの設定も、すべての描画方法で共有する
        self.color_scheme = ColorScheme(material_count=3)
        front_material, back_material, satellite_material = self.color_scheme.materials

        self.compositor = Compositor(pyxel.width, pyxel.height)

        light_map = PhongLightMap(
            self.light, ambient=0.25, diffuse=0.65, specular=0.3, shininess=32
        )

        def create_mode_nodes(geometry, material):
            # 描画ノード。MODES と同じ順に並べる
            shared = (geometry, self.light, material)
            return [
                WireframeNode(*shared),
                HiddenLineNode(*shared),
                FlatNode(*shared),
                GouraudNode(*shared),
                PhongNode(geometry, material, light_map),
            ]

        def create_nodes(material):
            return [create_mode_nodes(geo, material) for _, geo in geometries]

        def create_borders():
            return [BorderNode(geometry) for _, geometry in geometries]

        self.front_sphere = Sphere(
            FRONT_POSITION,
            SPHERE_RADIUS,
            create_nodes(front_material),
            create_borders(),
        )
        self.back_sphere = Sphere(
            BACK_POSITION, SPHERE_RADIUS, create_nodes(back_material), create_borders()
        )
        self.satellite = Satellite(
            ORBIT,
            ORBIT_RADIUS,
            ORBIT_SPEED,
            SATELLITE_RADIUS,
            create_nodes(satellite_material),
            create_borders(),
        )
        self.spheres = [self.back_sphere, self.front_sphere, self.satellite]

        # キーで切り替える設定
        self.mode = Option(pyxel.KEY_M, "M: Mode", MODES, 4)
        self.dithering = Option(pyxel.KEY_D, "D: Dithering", DITHERINGS, 2)
        self.palette = Option(
            pyxel.KEY_P, "P: Palette", [(palette.name, palette) for palette in palettes]
        )
        self.opacity = Option(
            pyxel.KEY_O,
            "O: Opacity",
            [(f"{opacity:.0%}", opacity) for opacity in OPACITIES],
            1,
        )
        self.translucency = Option(
            pyxel.KEY_T, "T: Translucency", [("Mesh", False), ("Blend", True)], 1
        )
        self.geometry = Option(pyxel.KEY_G, "G: Geometry", geometries)
        self.border = Option(pyxel.KEY_B, "B: Border", OFF_ON)
        self.satellite_visible = Option(pyxel.KEY_S, "S: Satellite", OFF_ON, 1)
        # 画面に表示する順
        self.options = [
            self.mode,
            self.border,
            self.geometry,
            self.palette,
            self.dithering,
            self.opacity,
            self.translucency,
            self.satellite_visible,
        ]
        self.apply_options()

        # Pyxel Cube は右手座標系（カメラの正面が -Z）なので、
        # 移植元で z のマイナス側に置いていたカメラは、プラス側に置く
        self.scene = Node()
        self.scene.camera = Camera()
        self.scene.camera.transform = Mat4.look_at(
            Vec3(0, 0, CAMERA_DISTANCE), Vec3.ZERO
        )
        self.scene.camera.fov = CAMERA_FOV
        self.scene.camera.clear_color = 0
        for sphere in self.spheres:
            self.scene.add_child(sphere)

        self.last_time = time.time()
        self.frame_counter = 0
        self.current_fps = 0
        self.measure_start = 0.0

        pyxel.run(self.update, self.draw)

    def apply_options(self):
        """設定を球と色に反映する"""
        # 線だけの描画方法では、いつも線を表示し、ディザリングはしない
        has_faces = self.mode.value
        self.border.forced_index = None if has_faces else 1
        self.dithering.forced_index = None if has_faces else 0

        # 色を混ぜる半透明は、面を塗る描画方法でだけ使える。
        # 混色の早見表がないパレットでは、使えるのは Bayer のときだけ
        palette = self.palette.value
        dithering = self.dithering.value
        can_blend = has_faces and (
            palette.mixer is not None or dithering == ColorScheme.DITHER_BAYER
        )
        self.translucency.forced_index = None if can_blend else 0

        self.color_scheme.select(palette, dithering)
        self.front_sphere.opacity = self.opacity.value
        self.satellite.visible = self.satellite_visible.value
        for sphere in self.spheres:
            sphere.select_node(
                self.geometry.index, self.mode.index, has_faces and self.border.value
            )

    def sort_spheres(self):
        """
        奥の球から順に描画されるように、シーンにつなぎ直す

        陰線は Zバッファを無視して描くので、手前の球を後に描く必要がある
        """
        for sphere in sorted(self.spheres, key=lambda sphere: sphere.position.z):
            self.scene.remove_child(sphere)
            self.scene.add_child(sphere)

    def update(self):
        # 処理測定開始
        self.measure_start = time.time()

        # キーが押された設定を切り替える
        if any([option.update() for option in self.options]):
            self.apply_options()

        # 矢印キーで光源を動かす
        yaw = pyxel.btn(pyxel.KEY_RIGHT) - pyxel.btn(pyxel.KEY_LEFT)
        pitch = pyxel.btn(pyxel.KEY_UP) - pyxel.btn(pyxel.KEY_DOWN)
        self.light.rotate(yaw * LIGHT_SPEED, pitch * LIGHT_SPEED)

        # Update処理（球の回転と衛星の移動は、それぞれの on_update で行う）
        self.scene.update()
        self.sort_spheres()

        # FPS 計測
        now = time.time()
        self.frame_counter += 1
        if now - self.last_time >= 1.0:
            self.current_fps = self.frame_counter
            self.frame_counter = 0
            self.last_time = now

    def draw(self):
        # Draw処理（画面とZバッファのクリアも Pyxel Cube が行う）
        use_blend = self.translucency.value
        if use_blend or self.dithering.value == ColorScheme.DITHER_BAYER:
            blended_node = self.front_sphere if use_blend else None
            self.compositor.draw(self.scene, self.color_scheme, blended_node)
        else:
            self.scene.draw(0, 0, pyxel.width, pyxel.height)

        # Utilization%の計算
        frame_compute_time = time.time() - self.measure_start
        util_percent = int(min(1.0, frame_compute_time * FPS) * 100)

        palette = self.palette.value
        status = f"FPS {self.current_fps:<4} UTIL {util_percent}%"
        pyxel.text(5, 5, status, palette.text_color)
        pyxel.rect(77, 5, util_percent, 5, palette.text_color)  # 簡易バーグラフ

        # 設定の一覧
        for i, option in enumerate(self.options):
            option.draw(5, 20 + i * 10, palette)

        # 光源の方向（正の値が右・上）
        light = f"Arrows: Light     {self.light.yaw:.0f}, {self.light.pitch:.0f}"
        pyxel.text(5, 20 + len(self.options) * 10, light, palette.text_color)


App()
