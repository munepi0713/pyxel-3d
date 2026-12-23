import pyxel
from material import Material
from palette import MAX_STEP


class ColorScheme:
    """
    パレットとディザリングの設定。すべての球と描画方法で共有する

    material_colors は、球ごとの色番号の一覧（カラーパレットのときだけ使う）。
    """

    # ディザリングの種類（隣り合う2色の間に作れる中間は、順に 0, 1, 15 段階）
    DITHER_OFF = 0
    DITHER_CHECKER = 1
    DITHER_BAYER = 2
    DITHER_NAMES = ["OFF", "Checker", "Bayer 4x4"]

    def __init__(self, palettes, material_colors):
        self.palettes = palettes
        self.dithering = self.DITHER_BAYER

        # 番号 1〜255 を、球ごとに等分して割り当てる（0 は背景）
        count = MAX_STEP // len(material_colors)
        self.materials = [
            Material(self, color, range(1 + i * count, 1 + (i + 1) * count))
            for i, color in enumerate(material_colors)
        ]
        self.select_palette(0)

    @property
    def palette(self):
        return self.palettes[self.palette_index]

    def select_palette(self, index):
        self.palette_index = index % len(self.palettes)
        pyxel.colors[:] = self.palette.colors
        self.channel_tables = self.create_channel_tables()
        self.update_materials()

    def select_dithering(self, dithering):
        self.dithering = dithering % len(self.DITHER_NAMES)
        self.update_materials()

    def update_materials(self):
        for material in self.materials:
            material.update_texture_tables()

    def create_channel_tables(self):
        """Material.code の番号 → 成分の明るさ（0〜255） の表を、成分ごとに作る"""
        if not self.palette.shading:
            return [bytes(range(MAX_STEP + 1))]  # 番号がそのまま明るさになる

        tables = [bytearray(MAX_STEP + 1) for _ in range(3)]  # 赤、緑、青
        for material in self.materials:
            for code, color in material.code_colors():
                for table, value in zip(tables, color):
                    table[code] = value
        return tables
