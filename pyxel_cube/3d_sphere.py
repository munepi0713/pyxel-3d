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
OPACITIES = [0.5, 0.25, 1.0, 0.75]

# 描画方法の一覧: (切り替えキー, 表示名, 面を塗るかどうか)
MODES = [
    (pyxel.KEY_1, "1: Wireframe", False),
    (pyxel.KEY_2, "2: Hidden line", False),
    (pyxel.KEY_3, "3: Flat shading", True),
    (pyxel.KEY_4, "4: Gouraud shading", True),
    (pyxel.KEY_5, "5: Phong shading", True),
]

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
        self.geometries = [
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

        # パレットとディザリングの設定も、すべての描画方法で共有する
        self.color_scheme = ColorScheme(
            [
                rgb_3_extended,
                pyxel_16_extended,
                Palette("Gray 32", gray_32, 4, 14, 31),
                Palette("Gray 16", gray_16, 2, 8, 15),
                pyxel_16,
            ],
            material_count=3,
        )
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
            return [create_mode_nodes(geo, material) for _, geo in self.geometries]

        def create_borders():
            return [BorderNode(geometry) for _, geometry in self.geometries]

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
        self.select_opacity(0)
        self.blending = True  # 半透明の表現（True: 混合、False: 網目）
        self.geometry_index = 0
        self.border = False  # 面の境界線（面を塗る描画方法でだけ切り替えられる）
        self.select_mode(len(MODES) - 1)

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

    def select_mode(self, index):
        self.mode_index = index
        self.update_visible_nodes()

    def select_geometry(self, index):
        self.geometry_index = index % len(self.geometries)
        self.update_visible_nodes()

    def update_visible_nodes(self):
        # 線だけの描画方法には境界線の設定は関係なく、いつも線が描かれる
        _, _, has_faces = MODES[self.mode_index]
        border_visible = self.border and has_faces
        for sphere in self.spheres:
            sphere.select_node(self.geometry_index, self.mode_index, border_visible)

    def sort_spheres(self):
        """
        奥の球から順に描画されるように、シーンにつなぎ直す

        陰線は Zバッファを無視して描くので、手前の球を後に描く必要がある
        """
        for sphere in sorted(self.spheres, key=lambda sphere: sphere.position.z):
            self.scene.remove_child(sphere)
            self.scene.add_child(sphere)

    def select_opacity(self, index):
        self.opacity_index = index % len(OPACITIES)
        self.front_sphere.opacity = OPACITIES[self.opacity_index]

    def update(self):
        # 処理測定開始
        self.measure_start = time.time()

        # 数字キーで描画方法を切り替える
        for i, (key, _, _) in enumerate(MODES):
            if pyxel.btnp(key):
                self.select_mode(i)

        # D キーでディザリングを切り替える
        if pyxel.btnp(pyxel.KEY_D):
            self.color_scheme.select_dithering(self.color_scheme.dithering + 1)

        # P キーでパレットを切り替える
        if pyxel.btnp(pyxel.KEY_P):
            self.color_scheme.select_palette(self.color_scheme.palette_index + 1)

        # O キーで手前の球の不透明度を切り替える
        if pyxel.btnp(pyxel.KEY_O):
            self.select_opacity(self.opacity_index + 1)

        # T キーで半透明の表現を切り替える
        if pyxel.btnp(pyxel.KEY_T):
            self.blending = not self.blending

        # G キーで球の形を切り替える
        if pyxel.btnp(pyxel.KEY_G):
            self.select_geometry(self.geometry_index + 1)

        # B キーで面の境界線の表示を切り替える
        if pyxel.btnp(pyxel.KEY_B):
            self.border = not self.border
            self.update_visible_nodes()

        # S キーで衛星の表示を切り替える
        if pyxel.btnp(pyxel.KEY_S):
            self.satellite.visible = not self.satellite.visible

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
        palette = self.color_scheme.palette
        dithering = self.color_scheme.dithering
        _, _, has_faces = MODES[self.mode_index]
        # Bayer と、色を混ぜる半透明は、面を塗る描画方法でだけ使える。
        # 混色の早見表がないパレットでは、混ぜられるのは Bayer のときだけ
        use_bayer = has_faces and dithering == ColorScheme.DITHER_BAYER
        can_blend = use_bayer or (has_faces and palette.mixer is not None)
        use_blend = self.blending and can_blend
        if use_bayer or use_blend:
            blended_node = self.front_sphere if use_blend else None
            self.compositor.draw(self.scene, self.color_scheme, blended_node)
        else:
            self.scene.draw(0, 0, pyxel.width, pyxel.height)

        # Utilization%の計算
        frame_compute_time = time.time() - self.measure_start
        util_percent = int(min(1.0, frame_compute_time * FPS) * 100)

        text_color = palette.text_color
        pyxel.text(5, 5, f"FPS {self.current_fps}", text_color)
        pyxel.text(5, 15, f"UTIL {util_percent}%", text_color)
        pyxel.rect(5, 25, util_percent, 5, text_color)  # 簡易バーグラフ

        # 描画方法の一覧（選択中のものを明るく表示する）
        for i, (_, label, _) in enumerate(MODES):
            selected = i == self.mode_index
            color = palette.highlight_color if selected else text_color
            pyxel.text(5, 40 + i * 10, label, color)

        # 光源の方向（正の値が右・上）
        light = f"Arrows: Light ({self.light.yaw:.0f}, {self.light.pitch:.0f})"
        pyxel.text(5, 100, light, text_color)

        dithering_name = ColorScheme.DITHER_NAMES[dithering]
        pyxel.text(5, 110, f"D: Dithering {dithering_name}", text_color)
        pyxel.text(5, 120, f"P: Palette {palette.name}", text_color)
        pyxel.text(5, 130, f"O: Opacity {self.front_sphere.opacity:.0%}", text_color)

        translucency = "Blend" if self.blending else "Mesh"
        if self.blending and not can_blend:
            translucency = "Mesh (Blend N/A)"
        pyxel.text(5, 140, f"T: Translucency {translucency}", text_color)

        geometry_name, _ = self.geometries[self.geometry_index]
        pyxel.text(5, 150, f"G: Geometry {geometry_name}", text_color)

        satellite = "ON" if self.satellite.visible else "OFF"
        pyxel.text(5, 160, f"S: Satellite {satellite}", text_color)

        border = "ON" if self.border else "OFF"
        if not has_faces:
            border = "ON (Always)"
        pyxel.text(5, 170, f"B: Border {border}", text_color)


App()
