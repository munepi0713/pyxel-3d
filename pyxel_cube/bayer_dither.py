import pyxel
from blend import blend

# 4x4 の Bayer 行列。数字の小さいピクセルから順に、次の番号の色に変わっていく
BAYER_MATRIX = [
    [0, 8, 2, 10],
    [12, 4, 14, 6],
    [3, 11, 1, 9],
    [15, 7, 13, 5],
]
SIZE = 4
LEVEL_COUNT = SIZE * SIZE


class BayerDither:
    """
    Bayer ディザリング（隣り合う2色の間に、15 段階の中間を作る）

    Pyxel Cube の Shading で作れる中間は、50% の市松模様の1段階だけなので、
    色の代わりに番号（Material.code）を画像に描いてもらい、
    ピクセルの位置ごとに異なるしきい値で色に変換してから画面に書き込む。
    番号は成分ごとの明るさ（0〜255）に直してから処理する。成分は、
    階調パレットでは1つ、カラーパレットでは赤・緑・青の3つある。

    1ピクセルずつ処理すると遅いので、4列おきに取り出したピクセルを
    bytes.translate でまとめて色に変換する。同じ列でも行によってしきい値が
    異なるので、列全体を1つの大きな整数とみなしたビット演算（マスク）で、
    そのしきい値の行だけを取り出す。
    """

    def __init__(self, width, height):
        # 模様が画面の端でずれないように、大きさは 4 の倍数に限る
        if width % SIZE or height % SIZE:
            raise ValueError("width and height must be multiples of 4")
        self.width = width
        self.height = height
        self.image = pyxel.Image(width, height)
        self.row_masks = [self.create_row_mask(y) for y in range(SIZE)]
        self.tables = {}  # (階調数, 重み) → しきい値ごとの変換表

    def create_row_mask(self, y):
        """4列おきに取り出したピクセルのうち、4行ごとの y 行目だけ 0xFF にする"""
        row_width = self.width // SIZE
        rows = [(b"\xff" if i == y else b"\0") * row_width for i in range(SIZE)]
        return int.from_bytes(b"".join(rows) * (self.height // SIZE), "little")

    def get_tables(self, level_count, weight):
        key = (level_count, weight)
        if key not in self.tables:
            self.tables[key] = self.create_tables(level_count, weight)
        return self.tables[key]

    def create_tables(self, level_count, weight):
        """成分の明るさ → 階調 * 重み の表を、しきい値ごとに作る"""
        max_level = level_count - 1
        tables = []
        for level in range(LEVEL_COUNT):
            threshold = (level + 0.5) / LEVEL_COUNT
            tables.append(
                bytes(
                    # 端数が 1 - threshold 以上なら、次の階調になる
                    min(max_level, int(i / 255 * max_level + threshold)) * weight
                    for i in range(256)
                )
            )
        return tables

    def draw(self, scene, color_scheme, blended_node=None):
        """
        scene を画面全体に描画する

        blended_node を指定すると、そのノードの半透明（opacity）を、
        網目ではなく明るさを混ぜて表現する
        """
        tables = color_scheme.channel_tables
        if blended_node is None or blended_node.opacity >= 1:
            image = self.render(scene)
            channels = [image.translate(table) for table in tables]
        else:
            opacity = blended_node.opacity
            back, front = self.render_layers(scene, blended_node)
            channels = [
                blend(back.translate(table), front.translate(table), opacity)
                for table in tables
            ]
        # 成分ごとの階調数（すべての成分の階調の組み合わせが、パレットの色数になる）
        level_count = round(len(color_scheme.palette.colors) ** (1 / len(channels)))
        self.present(channels, level_count)

    def render(self, scene):
        """scene を画面の代わりに画像へ描き、番号のバイト列を返す"""
        scene.draw(0, 0, self.width, self.height, target=self.image)
        return bytes(self.image.data_ptr())

    def render_layers(self, scene, node):
        """node を消した画像と、不透明にした画像を返す"""
        opacity = node.opacity

        node.visible = False
        back = self.render(scene)

        node.visible = True
        node.opacity = 1
        front = self.render(scene)

        node.opacity = opacity
        return back, front

    def present(self, channels, level_count):
        """成分ごとの明るさを色番号に変換して画面に書き込む"""
        # 上下の何も描かれていない部分（明るさ 0）を省く。
        # 模様がずれないように、4行単位で切り取る
        block = self.width * SIZE
        size = self.width * self.height
        start = min(size - len(data.lstrip(b"\0")) for data in channels)
        end = max(len(data.rstrip(b"\0")) for data in channels)
        start = start // block * block
        end = -(-end // block) * block

        pyxel.cls(0)
        screen = memoryview(pyxel.screen.data_ptr()).cast("B")[start:end]
        for x in range(SIZE):
            result = 0
            for i, data in enumerate(channels):
                column = data[start + x : end : SIZE]
                tables = self.get_tables(level_count, level_count**i)
                for mask, levels in zip(self.row_masks, BAYER_MATRIX):
                    colors = column.translate(tables[levels[x]])
                    # 成分ごとの値を足し合わせると、色番号になる
                    result += int.from_bytes(colors, "little") & mask
            screen[x::SIZE] = result.to_bytes(len(screen) // SIZE, "little")
