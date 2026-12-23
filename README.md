

# Pyxel で 3D やってみる

Qiita記事 [【AI と一緒に作る 3D！】（Part 1）Pyxelでワイヤーフレームレンダリングを実装するまで](https://qiita.com/munepi0713/items/00b57ea650dfd45f0d42)、【AI と一緒に作る 3D！】（Part 2）Pyxelで多階調フォンレンダリングをする のコードです。

![ワイヤーフレームレンダラー](THUMBNAIL.gif)

![フォンシェーディングレンダラー](THUMBNAIL2.gif)

[遊んでみる](https://kitao.github.io/pyxel/wasm/launcher/?run=munepi0713.pyxel-3d.wireframe)



## Pyxel Cube 版

[`pyxel_cube/`](pyxel_cube) は、同じものを Pyxel 3.0 で追加された 3D ライブラリ [Pyxel Cube](https://github.com/kitao/pyxel/blob/main/docs/user-guide-cube.md) で書き直したバージョンです。Pyxel 3.0 以降が必要です。

```sh
pip install -U pyxel
pyxel run pyxel_cube/3d_sphere.py
```

同じ大きさの球が手前と奥に2つあり、奥の球は半分ほどが手前の球に重なっています。手前の球は半透明にできます。直径が3分の1の衛星が、手前の球のまわりを回り続けます。

表示方法などの設定は、実行中にキーで切り替えられます。画面の上部にすべての選択肢が並び、選択中のものが白黒反転で表示されます。キーを押すたびに右隣の選択肢に移り、右端の次は左端に戻ります。

| キー | 設定 | 選択肢（**太字**は起動時） |
| --- | --- | --- |
| M | 表示方法 | Wireframe（ワイヤーフレーム）、Hidden line（陰線を暗く表示）、Flat、Gouraud、**Phong** |
| B | 面の境界線 | **OFF**、ON |
| G | 球の形 | **Icosphere**（正二十面体を細分化）、UV sphere（緯度・経度で分割） |
| P | パレット | **RGB 3 Extended**、Pyxel 16 Extended、Gray 32、Gray 16、Pyxel 16 |
| D | ディザリング | OFF、Checker、**Bayer 4x4** |
| O | 手前の球の不透明度 | 25%、**50%**、75%、100% |
| T | 半透明の表現 | Mesh、**Blend** |
| S | 衛星 | OFF、**ON** |
| 矢印 | 光源の方向 | 上下左右に動かす |

ほかの設定との組み合わせで選べない選択肢は、暗く表示されます。線だけの表示方法（Wireframe と Hidden line）では、境界線は ON、ディザリングは OFF、半透明の表現は Mesh に固定されます。

光源は位置を持たない平行光源で、パレットとディザリングの設定とともに、すべての表示方法で共有しています。

ディザリングで隣り合う2色の間に作れる中間は、Pyxel Cube の `Shading` による Checker（市松模様）では1段階、`bayer_dither.py` で実装した Bayer では15段階です（グレー32色では、明るさを256段階で計算しているため約7段階）。起動時は Bayer です。

半透明の表現は2種類あります。

- **Blend**（起動時）: `compositor.py` で実装したもので、手前と奥の色を混ぜます。面を塗る表示方法（Flat、Gouraud、Phong）で、ディザリングが Bayer のときに使えます。RGB 3 Extended と Pyxel 16 Extended では、ディザリングの種類によらず使えます。使えないときは Mesh になります。
- **Mesh**: Pyxel Cube の `Node.opacity` によるもので、手前の球のピクセルを規則的な模様で間引き、すき間から奥を見せます。

パレットの使い方は2種類あります。

- **RGB 3 Extended** と **Pyxel 16 Extended**: 球ごとに違う色番号を指定します。どちらも、もとになる色の後ろに、次の色を足した256色のパレットです。
  - 各色の明暗: 明るさに応じた濃淡は、Pyxel Cube の `Shading` がパレットの中から自動で選びます。明暗の色を足しておくと、なめらかな濃淡が選ばれます。
  - 混ぜた色: 手前の球越しに、ほかの球と背景が見えるときの色です。Blend では、「手前の色番号 × 奥の色番号 → 混ざった色番号」の早見表（`color_mixer.py`）を引きます。

  もとになる色は、RGB 3 Extended では原色に近い鮮やかな青・赤・緑（と、背景や文字に使う黒・グレー・白）、Pyxel 16 Extended では Pyxel 標準16色（0〜15番にそのまま残ります）です。
- **グレーと Pyxel 標準16色**: 色番号の順に明るさを割り当てます。Pyxel 標準16色は暗い順に並んでいないので、明るさによって色相が変わります。

| 元のコード | Pyxel Cube 版 | 置き換え方 |
| --- | --- | --- |
| `wireframe.py` | `3d_sphere.py` | 描画クラスをコードで差し替える代わりに、キーで切り替える |
| `threed.py` | `geometry.py` | 座標変換・クリッピング・投影は `Node` / `Camera` / `Mat4` に任せ、形状データだけを持つ |
| `wireframe_renderer.py` | `wireframe_node.py` | 辺を1本ずつ、光の当たり方に応じた明るさで描画 |
| `hidden_line_renderer.py` | `hidden_line_node.py`<br>`flat_node.py` | 面のソートを Zバッファに、明るさ計算を `Shading` に置き換え |
| `gouraud_renderer.py`<br>`z_gouraud_renderer.py` | `gouraud_node.py` | 頂点の明るさを UV にして、階調を並べたテクスチャを引く |
| `phong_renderer.py` | `phong_node.py` | 視線を基準に測った頂点の法線を UV にして、計算済みのライトマップを引く |
