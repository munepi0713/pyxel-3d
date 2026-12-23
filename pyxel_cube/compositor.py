import pyxel
from bayer_dither import SIZE, BayerDither
from blend import blend


class Compositor:
    """
    Pyxel Cube で画面の代わりに画像へ描き、加工してから画面に書き込む

    Pyxel Cube にない、次の2つの表現のために使う。
    - Bayer ディザリング: 色の代わりに番号（Material.code）を描いてもらい、
      ピクセルの位置ごとに異なるしきい値で色に変換する。
    - 色を混ぜる半透明: 半透明のノードがある画像とない画像を描き、混ぜ合わせる。
    """

    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.image = pyxel.Image(width, height)
        self.bayer = BayerDither(width, height)

    def draw(self, scene, color_scheme, blended_node=None):
        """
        scene を画面全体に描画する

        blended_node を指定すると、そのノードの半透明（opacity）を、
        網目ではなく色を混ぜて表現する
        """
        if blended_node is None or blended_node.opacity >= 1:
            opacity = 1
            layers = [self.render(scene)]
        else:
            opacity = blended_node.opacity
            layers = self.render_layers(scene, blended_node)

        # 上下の何も描かれていない部分（番号 0）を省く。
        # ディザリングの模様がずれないように、4行単位で切り取る
        block = self.width * SIZE
        size = self.width * self.height
        start = min(size - len(data.lstrip(b"\0")) for data in layers) // block * block
        end = -(-max(len(data.rstrip(b"\0")) for data in layers) // block) * block

        pyxel.cls(0)
        if start < end:
            layers = [data[start:end] for data in layers]
            screen = memoryview(pyxel.screen.data_ptr()).cast("B")
            screen[start:end] = self.compose(layers, color_scheme, opacity)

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
        return [back, front]

    def compose(self, layers, color_scheme, opacity):
        """画像（1枚か、奥と手前の2枚）を1枚に混ぜて、色番号のバイト列を返す"""
        mixer = color_scheme.palette.mixer
        if mixer:
            # 先に色番号に変換してから、混色の早見表で混ぜる
            if color_scheme.dithering == color_scheme.DITHER_BAYER:
                tables = color_scheme.code_tables
                layers = [self.bayer.dither(data, tables) for data in layers]
            return mixer.blend(*layers, opacity) if len(layers) > 1 else layers[0]

        # 成分（階調パレットでは明るさ、RGB パレットでは赤・緑・青）ごとに
        # 混ぜてから変換する。成分ごとの値を足し合わせると、色番号になる
        result = 0
        for to_channel, tables in color_scheme.channel_tables:
            channels = [data.translate(to_channel) for data in layers]
            data = blend(*channels, opacity) if len(channels) > 1 else channels[0]
            result += int.from_bytes(self.bayer.dither(data, tables), "little")
        return result.to_bytes(len(layers[0]), "little")
