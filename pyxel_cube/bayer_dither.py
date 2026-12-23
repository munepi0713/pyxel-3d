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
    色の代わりに明るさの番号（0〜255）を画像に描いてもらい、
    ピクセルの位置ごとに異なるしきい値で色に変換してから画面に書き込む。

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
        self.tables = {}  # 色数 → しきい値ごとの変換表

    def create_row_mask(self, y):
        """4列おきに取り出したピクセルのうち、4行ごとの y 行目だけ 0xFF にする"""
        row_width = self.width // SIZE
        rows = [(b"\xff" if i == y else b"\0") * row_width for i in range(SIZE)]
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

    def draw(self, scene, color_count, blended_node=None):
        """
        scene を画面全体に描画する

        blended_node を指定すると、そのノードの半透明（opacity）を、
        網目ではなく明るさを混ぜて表現する
        """
        if blended_node is None or blended_node.opacity >= 1:
            data = self.render(scene)
        else:
            data = self.render_blended(scene, blended_node)
        self.present(data, color_count)

    def render(self, scene):
        """scene を画面の代わりに画像へ描き、明るさの番号のバイト列を返す"""
        scene.draw(0, 0, self.width, self.height, target=self.image)
        return bytes(self.image.data_ptr())

    def render_blended(self, scene, node):
        """node を消した画像と、不透明にした画像を混ぜる"""
        opacity = node.opacity

        node.visible = False
        back = self.render(scene)

        node.visible = True
        node.opacity = 1
        front = self.render(scene)

        node.opacity = opacity
        return blend(back, front, opacity)

    def present(self, data, color_count):
        """明るさの番号を色に変換して画面に書き込む"""
        if color_count not in self.tables:
            self.tables[color_count] = self.create_tables(color_count)
        tables = self.tables[color_count]

        # 上下の何も描かれていない部分（番号 0）を省く。
        # 模様がずれないように、4行単位で切り取る
        block = self.width * SIZE
        start = (len(data) - len(data.lstrip(b"\0"))) // block * block
        data = data[start:].rstrip(b"\0")
        data += bytes(-len(data) % block)

        pyxel.cls(0)
        screen = memoryview(pyxel.screen.data_ptr()).cast("B")
        screen = screen[start : start + len(data)]
        for x in range(SIZE):
            column = data[x::SIZE]
            result = 0
            for mask, levels in zip(self.row_masks, BAYER_MATRIX):
                colors = column.translate(tables[levels[x]])
                result |= int.from_bytes(colors, "little") & mask
            screen[x::SIZE] = result.to_bytes(len(column), "little")
