import pyxel


class Option:
    """
    キーを押すたびに、選択肢が順に切り替わる設定

    choices は (表示名, 値) の一覧、index は最初に選んでおくものの番号。
    ほかの設定との組み合わせで選べないときは、forced_index に番号を入れると、
    選択を覚えたまま、その選択肢に固定される。
    """

    NAME_X = 72  # 選択肢を表示し始める位置
    SPACING = 8  # 選択肢どうしの間隔

    def __init__(self, key, label, choices, index=0):
        self.key = key
        self.label = label
        self.choices = choices
        self.selected_index = index
        self.forced_index = None

    @property
    def index(self):
        if self.forced_index is not None:
            return self.forced_index
        return self.selected_index

    @property
    def value(self):
        return self.choices[self.index][1]

    def update(self):
        """キーが押されたら次の選択肢に切り替え、切り替えたかどうかを返す"""
        if self.forced_index is not None or not pyxel.btnp(self.key):
            return False
        self.selected_index = (self.selected_index + 1) % len(self.choices)
        return True

    def draw(self, x, y, palette):
        """すべての選択肢を横に並べ、選択中のものを白黒反転で表示する"""
        pyxel.text(x, y, self.label, palette.text_color)
        x += self.NAME_X
        for i, (name, _) in enumerate(self.choices):
            width = len(name) * pyxel.FONT_WIDTH
            if i == self.index:
                pyxel.rect(x - 2, y - 1, width + 3, 7, palette.highlight_color)
                color = 0
            elif self.forced_index is not None:
                color = palette.hidden_color  # 今は選べない
            else:
                color = palette.text_color
            pyxel.text(x, y, name, color)
            x += width + self.SPACING
