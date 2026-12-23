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
        # Bayer ディザリングで、番号を色に変換する表
        if self.palette.mixer:
            self.code_tables = self.create_code_tables()
        else:
            self.channel_tables = self.create_channel_tables()
        self.update_materials()

    def select_dithering(self, dithering):
        self.dithering = dithering % len(self.DITHER_NAMES)
        self.update_materials()

    def update_materials(self):
        for material in self.materials:
            material.update_texture_tables()

    def create_code_tables(self):
        """Material.code の番号 → 色番号 の表を、Bayer のしきい値ごとに作る"""
        tables = []
        for offset_index in range(len(OFFSETS)):
            table = bytearray(MAX_STEP + 1)
            for material in self.materials:
                material.fill_code_table(table, offset_index)
            tables.append(bytes(table))
        return tables

    def create_channel_tables(self):
        """
        成分ごとに、次の2つの表の組を作る

        - Material.code の番号 → 成分の明るさ（0〜255）
        - 成分の明るさ → 階調 * 重み（Bayer のしきい値ごと）
        """
        if self.palette.shading:
            to_channels = [bytearray(MAX_STEP + 1) for _ in range(3)]  # 赤、緑、青
            for material in self.materials:
                for code, color in material.code_colors():
                    for table, value in zip(to_channels, color):
                        table[code] = value
        else:
            to_channels = [bytes(range(MAX_STEP + 1))]  # 番号がそのまま明るさになる

        # 成分ごとの階調数（すべての成分の階調の組み合わせが、パレットの色数になる）
        level_count = round(len(self.palette.colors) ** (1 / len(to_channels)))
        max_level = level_count - 1
        return [
            (
                to_channel,
                [
                    bytes(
                        min(max_level, int(value / MAX_STEP * max_level + offset))
                        * level_count**i
                        for value in range(MAX_STEP + 1)
                    )
                    for offset in OFFSETS
                ],
            )
            for i, to_channel in enumerate(to_channels)
        ]
