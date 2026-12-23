from typing import NamedTuple

from color_mixer import ColorMixer
from oklab import oklab_to_rgb, rgb_to_oklab
from pyxel.cube import Shading

# 画像に描く「明るさの番号」の最大値。0 が最も暗く、255 が最も明るい
MAX_STEP = 255


class Palette(NamedTuple):
    """
    画面に表示する色の一覧。使い方は2種類ある

    - 階調パレット（shading なし）: 色番号をそのまま明るさとみなす（0 が最も暗い）。
      Pyxel 標準パレットは暗い順に並んでいないので、明るさによって色相が変わる。
    - カラーパレット（shading あり）: 球ごとに違う色番号を指定する。
      明るさに応じた濃淡は、Pyxel Cube の Shading がパレットの中から選ぶ。
    """

    name: str
    colors: list  # pyxel.colors に設定する RGB 値
    hidden_color: int  # 陰線の色
    text_color: int
    highlight_color: int
    material_colors: tuple = ()  # 球ごとの色番号（手前、奥、衛星）
    shading: Shading | None = None
    mixer: ColorMixer | None = None  # 混色の早見表


def create_rgb_palette(name, level_count, hidden_level, text_level, material_rgbs):
    """
    赤・緑・青の階調のすべての組み合わせを並べた、カラーパレットを作る

    色番号 = 赤 + 緑 * 階調数 + 青 * 階調数の2乗
    """
    levels = [round(i / (level_count - 1) * 255) for i in range(level_count)]
    colors = [r << 16 | g << 8 | b for b in levels for g in levels for r in levels]
    gray = 1 + level_count + level_count**2  # この数の倍数が無彩色になる
    return Palette(
        name,
        colors,
        hidden_level * gray,
        text_level * gray,
        (level_count - 1) * gray,
        tuple(colors.index(rgb) for rgb in material_rgbs),
        Shading(colors),
    )


def create_extended_palette(name, base, material_colors, opacities):
    """
    階調パレット base の色番号をそのまま残し、後ろに次の色を足したカラーパレットを作る

    1. 各色の明暗: Shading が、どの色にもなめらかな濃淡を選べるようになる
    2. 混ぜた色: 手前の球（material_colors の最初の色）越しに、ほかの球と背景が
       見えるときの色
    """
    colors = list(base.colors)
    for rgb in base.colors:
        for level in range(Shading.LEVEL_COUNT):
            shade = create_shade(rgb, level)
            if shade not in colors:
                colors.append(shade)
    shading = Shading(colors)

    def shades(color):
        return {c for i in range(Shading.LEVEL_COUNT) for c in shading[color, i]}

    front, *others = material_colors
    # 背景と、フラットシェーディングの輪郭線は 0 番の色で描かれる
    front_colors = sorted({0} | shades(front))
    back_colors = sorted({0}.union(*map(shades, others)))
    # 混ぜた色は shading を作った後に足すので、濃淡には使われない
    mixer = ColorMixer(colors, front_colors, back_colors, opacities)

    return base._replace(
        name=name,
        colors=colors,
        material_colors=material_colors,
        shading=shading,
        mixer=mixer,
    )


def create_shade(rgb, level):
    """
    色の明暗を作る（level は Shading の濃淡の段階と同じで、5 が元の色）

    Shading は、この色に近い色をパレットから探す。同じ式で作った色を
    パレットに入れておけば、ぴったりの色が見つかる
    """
    lightness, a, b = rgb_to_oklab(rgb)
    if level <= 5:
        # 光の量を、最も暗い段階で半分にする
        scale = (0.5 + 0.1 * level) ** (1 / 3)
        return oklab_to_rgb((lightness * scale, a * scale, b * scale))
    amount = (level - 5) / 2
    lift = min(0.18, lightness * 0.3, (1 - lightness) * 0.8)
    chroma = 1 - 0.3 * amount
    return oklab_to_rgb((lightness + lift * amount, a * chroma, b * chroma))
