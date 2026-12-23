from typing import NamedTuple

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
    shading: Shading | None = None


def create_rgb_palette(name, level_count, hidden_level, text_level):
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
        Shading(colors),
    )
