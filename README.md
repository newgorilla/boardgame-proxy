# プロキシ印刷（2L判 1枚に4面付け）

4 枚の画像を 2×2 に並べ、コンビニの写真プリント 2L判（127×178mm）に
収まる印刷用画像を自動作成します。

## 使い方

1. `images/` に 4 枚の画像を入れる（1=左上, 2=右上, 3=左下, 4=右下）。
   同じ画像を 4 枚並べたいときは、同じ画像を 1〜4 の名前で 4 つ入れる。
2. アップロードすると GitHub Actions が自動で処理し、`out/` が更新されます。
3. 公開ページ <https://newgorilla.github.io/boardgame-proxy/> を開いて、使うパターンの画像を保存（「写真」に保存）。
4. コンビニのプリントアプリでサイズ **2L判**・**フチなし** を選んで印刷。
   印刷後、中央で 2×2 に4分割するとカード 4 枚になります。

## 出力

- `out/print_<id>.jpg`：config.json の variants ごとの 2L判ちょうど（1500×2102px）の 1 枚の画像
- `out/preview_<id>.jpg`：確認用プレビュー
- `out/report.json`：各パターンの余白・カード寸法・切り落とし量の記録

## 設定（`config.json`）

| 項目 | 説明 |
|---|---|
| `paper` | `2L` / `L` / `A4` / `A3` |
| `dpi` | 印刷解像度（既定 300） |
| `fit` | `cover`=比率を合わせて切り抜き / `contain`=全部入れて余白 |
| `variants` | 余白パターンの配列。各要素が `id`, `label`, `left`, `right`, `top`, `bottom`(mm) |

余白は四辺それぞれ mm 指定。左右・上下で同じ値を両側に入れると、用紙の中央がちょうどカードの境目になります（中央で切るカッター用）。

## ローカルで動かす

```bash
pip install pillow
python compose.py
```

## 全カードの印刷シート（print/）

B01〜B49 の49種を 2L判4面付けにした印刷用シート（17枚）は
<https://newgorilla.github.io/boardgame-proxy/print.html> にあります。
B01〜B16は2枚ずつ、B17〜B49は1枚ずつ（計65面）。QRは各カード左下に焼き込み済み。
`print/manifest.json` に各シートのカードの並び（左上→右上→左下→右下）を記録。
