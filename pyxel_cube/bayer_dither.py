# 4x4 の Bayer 行列。数字の大きいピクセルから順に、次の番号の色に変わっていく
BAYER_MATRIX = [
    [0, 8, 2, 10],
    [12, 4, 14, 6],
    [3, 11, 1, 9],
    [15, 7, 13, 5],
]
SIZE = 4
LEVEL_COUNT = SIZE * SIZE

# 行列の数字ごとの、値に足してから切り捨てる量。数字が大きいピクセルほど、
# 小さな端数でも次の番号の色になる
OFFSETS = [(level + 0.5) / LEVEL_COUNT for level in range(LEVEL_COUNT)]


class BayerDither:
    """
    Bayer ディザリング（隣り合う2色の間に、15 段階の中間を作る）

    Pyxel Cube の Shading で作れる中間は、50% の市松模様の1段階だけなので、
    ピクセルの位置ごとに異なるしきい値で、番号を色に変換する。

    1ピクセルずつ処理すると遅いので、4列おきに取り出したピクセルを
    bytes.translate でまとめて色に変換する。同じ列でも行によってしきい値が
    異なるので、列全体を1つの大きな整数とみなしたビット演算（マスク）で、
    そのしきい値の行だけを取り出す。
    """

    def __init__(self, width, height):
        # 模様が画面の端でずれないように、大きさは 4 の倍数に限る
        if width % SIZE or height % SIZE:
            raise ValueError("width and height must be multiples of 4")
        self.row_masks = [self.create_row_mask(width, height, y) for y in range(SIZE)]

    def create_row_mask(self, width, height, y):
        """4列おきに取り出したピクセルのうち、4行ごとの y 行目だけ 0xFF にする"""
        rows = [(b"\xff" if i == y else b"\0") * (width // SIZE) for i in range(SIZE)]
        return int.from_bytes(b"".join(rows) * (height // SIZE), "little")

    def dither(self, data, tables):
        """
        番号のバイト列を、色番号のバイト列に変換する

        data は4行単位で切り取った画像、tables は OFFSETS の値ごとの変換表
        """
        result = bytearray(len(data))
        for x in range(SIZE):
            column = data[x::SIZE]
            colors = 0
            for mask, levels in zip(self.row_masks, BAYER_MATRIX):
                converted = column.translate(tables[levels[x]])
                colors |= int.from_bytes(converted, "little") & mask
            result[x::SIZE] = colors.to_bytes(len(column), "little")
        return bytes(result)
