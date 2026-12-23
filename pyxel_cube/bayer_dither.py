import pyxel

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
    色の代わりに明るさの番号（0〜255）を画像に描いてもらい、
    ピクセルの位置ごとに異なるしきい値で色に変換してから画面に書き込む。

    1ピクセルずつ処理すると遅いので、しきい値が同じピクセルをまとめて変換する。
    bytes.translate で全ピクセルを一度に色へ変換し、画面全体を1つの大きな整数と
    みなしたビット演算（マスク）で、そのしきい値のピクセルだけを取り出す。
    """

    def __init__(self, width, height):
        # マスクの模様が画面の端でずれないように、大きさは 4 の倍数に限る
        if width % SIZE or height % SIZE:
            raise ValueError("width and height must be multiples of 4")
        self.width = width
        self.height = height
        self.image = pyxel.Image(width, height)
        self.masks = [self.create_mask(level) for level in range(LEVEL_COUNT)]
        self.tables = {}  # 色数 → しきい値ごとの変換表

    def create_mask(self, level):
        """Bayer 行列の値が level のピクセルだけ 0xFF にしたマスクを作る"""
        rows = [
            bytes(0xFF if value == level else 0 for value in row) * (self.width // SIZE)
            for row in BAYER_MATRIX
        ]
        return int.from_bytes(b"".join(rows) * (self.height // SIZE), "little")

    def create_tables(self, color_count):
        """明るさの番号 → 色番号 の表を、しきい値ごとに作る"""
        tables = []
        for level in range(LEVEL_COUNT):
            threshold = (level + 0.5) / LEVEL_COUNT
            tables.append(
                bytes(
                    # 端数が 1 - threshold 以上なら、次の番号の色になる
                    min(color_count - 1, int(i / 255 * (color_count - 1) + threshold))
                    for i in range(256)
                )
            )
        return tables

    def render(self, scene):
        """scene を画面の代わりに画像へ描き、明るさの番号のバイト列を返す"""
        scene.draw(0, 0, self.width, self.height, target=self.image)
        return bytes(self.image.data_ptr())

    def present(self, data, color_count):
        """明るさの番号を色に変換して画面に書き込む"""
        if color_count not in self.tables:
            self.tables[color_count] = self.create_tables(color_count)

        # 上下の何も描かれていない部分（番号 0）を省く。
        # 模様がずれないように、4行単位で切り取る
        block = self.width * SIZE
        start = (len(data) - len(data.lstrip(b"\0"))) // block * block
        data = data[start:].rstrip(b"\0")
        data += bytes(-len(data) % block)

        result = 0
        for mask, table in zip(self.masks, self.tables[color_count]):
            result |= int.from_bytes(data.translate(table), "little") & mask

        pyxel.cls(0)
        screen = memoryview(pyxel.screen.data_ptr()).cast("B")
        screen[start : start + len(data)] = result.to_bytes(len(data), "little")
