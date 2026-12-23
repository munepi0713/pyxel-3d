import pyxel
from bayer_dither import OFFSETS
from material import Material
from palette import MAX_STEP


class ColorScheme:
    """
    パレットとディザリングの設定。すべての球と描画方法で共有する
    """

    # ディザリングの種類（隣り合う2色の間に作れる中間は、順に 0, 1, 15 段階）
    DITHER_OFF = 0
    DITHER_CHECKER = 1
    DITHER_BAYER = 2
    DITHER_NAMES = ["OFF", "Checker", "Bayer 4x4"]

    def __init__(self, palettes, material_count):
        self.palettes = palettes
        self.dithering = self.DITHER_BAYER

        # 番号 1〜255 を、球ごとに等分して割り当てる（0 は背景）
        count = MAX_STEP // material_count
        self.materials = [
            Material(self, i, range(1 + i * count, 1 + (i + 1) * count))
            for i in range(material_count)
        ]
        self.select_palette(0)

    @property
    def palette(self):
        return self.palettes[self.palette_index]

    def select_palette(self, index):
        self.palette_index = index % len(self.palettes)
        pyxel.colors[:] = self.palette.colors
        self.code_tables = self.create_code_tables()
        self.update_materials()

    def select_dithering(self, dithering):
        self.dithering = dithering % len(self.DITHER_NAMES)
        self.update_materials()

    def update_materials(self):
        for material in self.materials:
            material.update_texture_tables()

    def create_code_tables(self):
        """Material.code の番号 → 色番号 の表を、Bayer のしきい値ごとに作る"""
        if not self.palette.shading:
            max_level = len(self.palette.colors) - 1
            return [
                bytes(
                    min(max_level, int(step / MAX_STEP * max_level + offset))
                    for step in range(MAX_STEP + 1)
                )
                for offset in OFFSETS
            ]

        tables = []
        for offset_index in range(len(OFFSETS)):
            table = bytearray(MAX_STEP + 1)
            for material in self.materials:
                material.fill_code_table(table, offset_index)
            tables.append(bytes(table))
        return tables
