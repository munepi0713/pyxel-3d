from math import dist

from oklab import rgb_to_oklab


class ColorMixer:
    """
    混色の早見表: 手前の色番号 × 奥の色番号 → 混ざって見える色番号

    Shading が「色 × 明るさ → 色」の表なのに対し、これは「色 × 色 → 色」の表で、
    並びに規則のないパレットでも、半透明で重なった色を表せる。

    front_colors と back_colors は、手前と奥に現れる色番号の一覧。
    混ぜた結果に近い色がパレットに足りなければ、256色になるまで colors に追加する。
    """

    MAX_COLOR_COUNT = 256

    def __init__(self, colors, front_colors, back_colors, opacities):
        # 混ぜた結果の RGB 値を、すべての組み合わせについて計算する
        mixtures = {
            (opacity, front, back): mix_rgb(colors[front], colors[back], opacity)
            for opacity in opacities
            for front in front_colors
            for back in back_colors
        }
        # 背景（0 番の色）と混ざった色は、広い範囲に見えるので優先する
        background = {rgb for (_, _, back), rgb in mixtures.items() if back == 0}
        nearest = self.add_colors(colors, set(mixtures.values()), background)

        # 不透明度 → 手前の色番号 → 「奥の色番号 → 混ざった色番号」の表
        self.tables = {
            opacity: {front: bytearray(256) for front in front_colors}
            for opacity in opacities
        }
        for (opacity, front, back), rgb in mixtures.items():
            self.tables[opacity][front][back] = nearest[rgb]

        # 手前の色のピクセルだけを取り出す表と、それ以外を取り出す表
        self.masks = {
            front: bytes(0xFF if i == front else 0 for i in range(256))
            for front in front_colors
        }
        self.others = bytes(0 if i in self.masks else i for i in range(256))

    def add_colors(self, colors, targets, priority):
        """
        targets の色を colors に追加し、target → 最も近い色番号 の辞書を返す

        すべては入りきらないので、今のパレットでは一番うまく表せない色
        （最も近い色との差が最大の色）から順に追加する。
        priority の色は、ほかの色より先に、すべてをそのまま追加する
        """
        labs = {rgb: rgb_to_oklab(rgb) for rgb in sorted(targets)}
        palette_labs = [rgb_to_oklab(rgb) for rgb in colors]
        nearest = {
            rgb: min((dist(lab, other), i) for i, other in enumerate(palette_labs))
            for rgb, lab in labs.items()
        }
        while len(colors) < self.MAX_COLOR_COUNT:
            missing = [rgb for rgb in nearest if nearest[rgb][0] > 0]
            if not missing:
                break  # すべての色をそのまま表せる
            worst = max(missing, key=lambda rgb: (rgb in priority, nearest[rgb]))
            index = len(colors)
            colors.append(worst)
            for rgb, lab in labs.items():
                nearest[rgb] = min(nearest[rgb], (dist(lab, labs[worst]), index))
        return {rgb: index for rgb, (_, index) in nearest.items()}

    def blend(self, back, front, opacity):
        """2枚の画像（色番号のバイト列）を、早見表を使って混ぜる"""
        # 1ピクセルずつ処理すると遅いので、手前の色ごとに、奥の画像全体を表で変換し、
        # 手前がその色のピクセルだけを取り出して重ね合わせる
        result = int.from_bytes(front.translate(self.others), "little")
        for color, table in self.tables[opacity].items():
            if color in front:
                mask = int.from_bytes(front.translate(self.masks[color]), "little")
                result |= int.from_bytes(back.translate(table), "little") & mask
        return result.to_bytes(len(front), "little")


def mix_rgb(front, back, opacity):
    rgb = 0
    for shift in (16, 8, 0):
        a, b = front >> shift & 0xFF, back >> shift & 0xFF
        rgb |= round(a * opacity + b * (1 - opacity)) << shift
    return rgb
