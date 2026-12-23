from typing import NamedTuple

import pyxel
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

    # テクスチャに入れる「明るさの番号」の個数。0 が最も暗く、255 が最も明るい
    STEP_COUNT = 256

    def __init__(self, palettes, dithering=True):
        self.palettes = palettes
        self.dithering = dithering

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

    def set_dithering(self, dithering):
        self.dithering = dithering
        self.update_texture_table()

    def shade(self, intensity):
        """明るさを、描画する2色の組に変換する"""
        value = intensity * (len(self.palette.colors) - 1)
        color = int(value)
        # 端数が 0.5 以上なら、次の番号の色との市松模様にする
        if self.dithering and value - color >= 0.5:
            return (color, color + 1)
        return (color, color)

    def update_texture_table(self):
        for step in range(self.STEP_COUNT):
            pair = self.shade(step / (self.STEP_COUNT - 1))
            # 明るさはテクスチャに含まれているので、面の明るさによらず同じ色にする
            for level in range(Shading.LEVEL_COUNT):
                self.texture_table[step, level] = pair
