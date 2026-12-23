from bayer_dither import OFFSETS
from light import AMBIENT
from palette import MAX_STEP
from pyxel.cube import Shading

# Shading が自動で作る濃淡の段階。元の色は 5 で、0〜4 は暗く、6〜7 は明るい
BASE_LEVEL = 5
MAX_LEVEL = Shading.LEVEL_COUNT - 1


class Material:
    """
    球の色。明るさ（0〜1）を画面の色に変換する

    index は球の番号で、カラーパレットではこれに対応する色を使う。
    codes は、カラーパレットで Bayer ディザリングをするときに、この球が使う番号の範囲。
    """

    def __init__(self, color_scheme, index, codes):
        self.color_scheme = color_scheme
        self.index = index
        self.codes = codes
        self.texture_tables = {}  # diffuse_max → 表

    @property
    def color(self):
        """球の色番号（カラーパレットのときだけ使える）"""
        return self.color_scheme.palette.material_colors[self.index]

    def shading_level(self, intensity, diffuse_max):
        """
        明るさを、Shading の濃淡の段階（0〜7 の実数）に変換する

        diffuse_max は、鏡面反射がないときの明るさの最大値で、元の色に対応する。
        元の色より明るい段階は、鏡面反射だけで使う
        """
        if intensity <= diffuse_max:
            diffuse = max(0.0, intensity - AMBIENT) / (diffuse_max - AMBIENT)
            return diffuse * BASE_LEVEL
        specular = (intensity - diffuse_max) / (1 - diffuse_max)
        return BASE_LEVEL + specular * (MAX_LEVEL - BASE_LEVEL)

    def line_color(self, intensity):
        """線の明るさを色に変換する（線にはディザリングをしない）"""
        palette = self.color_scheme.palette
        if palette.shading:
            level = round(self.shading_level(intensity, 1.0))
            return palette.shading[self.color, level][0]
        return int(intensity * (len(palette.colors) - 1))

    def face_colors(self, intensity, diffuse_max=1.0):
        """面の明るさを、Shading に設定する2色の組に変換する"""
        color_scheme = self.color_scheme
        palette = color_scheme.palette
        # Bayer では色への変換を後で行うので、ここでは番号のままにする
        if color_scheme.dithering == color_scheme.DITHER_BAYER:
            code = self.code(intensity, diffuse_max)
            return (code, code)

        if palette.shading:
            level = round(self.shading_level(intensity, diffuse_max))
            color1, color2 = palette.shading[self.color, level]
        else:
            # 端数が 0.5 以上なら、次の番号の色との組にする
            value = intensity * (len(palette.colors) - 1)
            color1, color2 = int(value), int(value + 0.5)

        # 2色が異なると、画面上で市松模様（ディザリング）になる
        if color_scheme.dithering == color_scheme.DITHER_CHECKER:
            return (color1, color2)
        return (color1, color1)

    def code(self, intensity, diffuse_max):
        """
        明るさを、Bayer ディザリングのために画像に描く番号に変換する

        階調パレットでは明るさの番号そのもの、カラーパレットでは
        「どの球の、濃淡のどの段階か」を表す番号になる
        """
        if self.color_scheme.palette.shading:
            level = self.shading_level(intensity, diffuse_max)
            return self.codes[round(level / MAX_LEVEL * (len(self.codes) - 1))]
        return round(intensity * MAX_STEP)

    def code_levels(self):
        """この球が使う番号と、濃淡の段階（0〜7 の実数）を順に返す"""
        for i, code in enumerate(self.codes):
            yield code, i / (len(self.codes) - 1) * MAX_LEVEL

    def fill_code_table(self, table, offset_index):
        """番号 → 色番号 の表のうち、この球の番号の分を埋める"""
        shading = self.color_scheme.palette.shading
        for code, position in self.code_levels():
            level = min(MAX_LEVEL, int(position + OFFSETS[offset_index]))
            # Bayer 行列の前半と後半は市松模様に並ぶので、2色の組もそのまま表せる
            table[code] = shading[self.color, level][offset_index >= len(OFFSETS) // 2]

    def code_colors(self):
        """この球が使う番号と、その色 (赤, 緑, 青)（0〜255）を順に返す"""
        palette = self.color_scheme.palette
        # 濃淡の各段階の色。2色の組（市松模様）は、混ぜた色とみなす
        ramp = []
        for level in range(Shading.LEVEL_COUNT):
            pair = [palette.colors[i] for i in palette.shading[self.color, level]]
            ramp.append(
                [sum(rgb >> shift & 0xFF for rgb in pair) / 2 for shift in (16, 8, 0)]
            )

        # 段階と段階の間は、なめらかにつなぐ
        for code, position in self.code_levels():
            level = min(int(position), MAX_LEVEL - 1)
            t = position - level
            yield (
                code,
                [round(a + (b - a) * t) for a, b in zip(ramp[level], ramp[level + 1])],
            )

    def texture_table(self, diffuse_max=1.0):
        """
        明るさの番号 → 描画する2色 の表を返す

        Shading は「色番号 × 面の明るさ」から2色の組を引く表だが、色番号の代わりに
        明るさの番号を使えば、テクスチャの明るさを好きな色に変換できる。
        """
        if diffuse_max not in self.texture_tables:
            self.texture_tables[diffuse_max] = Shading([0] * (MAX_STEP + 1))
            self.update_texture_tables()
        return self.texture_tables[diffuse_max]

    def update_texture_tables(self):
        """パレットやディザリングが変わったときに、表を書き換える"""
        for diffuse_max, table in self.texture_tables.items():
            for step in range(MAX_STEP + 1):
                colors = self.face_colors(step / MAX_STEP, diffuse_max)
                # 明るさはテクスチャに含まれているので、面の明るさによらず同じ色にする
                for level in range(Shading.LEVEL_COUNT):
                    table[step, level] = colors
