from typing import NamedTuple

import pyxel
from bayer_dither import BayerDither
from blend import blend
from pyxel.cube import Shading


class Palette(NamedTuple):
    name: str
    colors: list  # pyxel.colors に設定する RGB 値
    hidden_color: int  # 陰線の色
    text_color: int
    highlight_color: int


class ColorScheme:
    """
    明るさ（0〜1）を画面の色に変換するクラス

    どのパレットでも、色番号をそのまま明るさの階調とみなす（0 が最も暗い）。
    Pyxel 標準パレットは暗い順に並んでいないので、明るさによって色相が変わる。

    パレットとディザリングの設定を持ち、すべての描画方法で共有する。
    """

    # ディザリングの種類（隣り合う2色の間に作れる中間は、順に 0, 1, 15 段階）
    DITHER_OFF = 0
    DITHER_CHECKER = 1
    DITHER_BAYER = 2
    DITHER_NAMES = ["OFF", "Checker", "Bayer 4x4"]

    # テクスチャに入れる「明るさの番号」の個数。0 が最も暗く、255 が最も明るい
    STEP_COUNT = 256

    def __init__(self, palettes, dithering=DITHER_BAYER):
        self.palettes = palettes
        self.dithering = dithering
        self.bayer = BayerDither(pyxel.width, pyxel.height)

        # 明るさの番号 → 描画する2色 の表。
        # Shading は「色番号 × 面の明るさ」から2色の組を引く表で、2色が異なると
        # 画面上で市松模様（ディザリング）になる。色番号の代わりに明るさの番号を
        # 使えば、テクスチャの明るさを好きなパレットの色に変換できる
        self.texture_table = Shading([0] * self.STEP_COUNT)
        self.select_palette(0)

    @property
    def palette(self):
        return self.palettes[self.palette_index]

    def select_palette(self, index):
        self.palette_index = index % len(self.palettes)
        pyxel.colors[:] = self.palette.colors
        self.update_texture_table()

    def select_dithering(self, dithering):
        self.dithering = dithering % len(self.DITHER_NAMES)
        self.update_texture_table()

    def line_color(self, intensity):
        """線の明るさを色に変換する（線にはディザリングをしない）"""
        return int(intensity * (len(self.palette.colors) - 1))

    def face_colors(self, intensity):
        """面の明るさを、Shading に設定する2色の組に変換する"""
        # Bayer では色への変換を後で行うので、ここでは明るさの番号のままにする
        if self.dithering == self.DITHER_BAYER:
            step = round(intensity * (self.STEP_COUNT - 1))
            return (step, step)

        value = intensity * (len(self.palette.colors) - 1)
        color = int(value)
        # 端数が 0.5 以上なら、次の番号の色との市松模様にする
        if self.dithering == self.DITHER_CHECKER and value - color >= 0.5:
            return (color, color + 1)
        return (color, color)

    def update_texture_table(self):
        for step in range(self.STEP_COUNT):
            colors = self.face_colors(step / (self.STEP_COUNT - 1))
            # 明るさはテクスチャに含まれているので、面の明るさによらず同じ色にする
            for level in range(Shading.LEVEL_COUNT):
                self.texture_table[step, level] = colors

    def can_blend(self, has_faces):
        """
        明るさを混ぜる半透明を使えるか。has_faces は面を塗る描画方法かどうか

        混ぜられるのは、色に変換する前の明るさの番号を画像に描くときだけ
        """
        return has_faces and self.dithering == self.DITHER_BAYER

    def draw(self, scene, has_faces, blended_node=None):
        """
        scene を画面全体に描画する

        blended_node を指定すると、そのノードの半透明（opacity）を、
        網目ではなく明るさを混ぜて表現する。使えないときは網目になる
        """
        if not self.can_blend(has_faces):
            scene.draw(0, 0, pyxel.width, pyxel.height)
            return

        if blended_node is None or blended_node.opacity >= 1:
            data = self.bayer.render(scene)
        else:
            data = self.render_blended(scene, blended_node)
        self.bayer.present(data, len(self.palette.colors))

    def render_blended(self, scene, node):
        """node を消した画像と、不透明にした画像を混ぜる"""
        opacity = node.opacity

        node.visible = False
        back = self.bayer.render(scene)

        node.visible = True
        node.opacity = 1
        front = self.bayer.render(scene)

        node.opacity = opacity
        return blend(back, front, opacity)
