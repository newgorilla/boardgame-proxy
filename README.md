# プロキシ印刷（2L判 × 4枚）

4 枚の画像を 2×2 に並べ、コンビニの写真プリント 2L判（127×178mm）に
正確に収まる印刷用ファイルを自動作成します。

## 使い方

1. `images/` に 4 枚の画像を入れる（ファイル名の順に **1 左上 → 2 右上 → 3 左下 → 4 右下**）。
   例：`1.png`, `2.png`, `3.png`, `4.png`（GitHub の Add file → Upload files からアップロード）。
2. アップロードすると GitHub Actions が自動で処理し、`out/` が更新されます。
3. 公開ページ <https://newgorilla.github.io/boardgame-proxy/> を開いて、4 枚を保存（「写真」に保存）。
4. コンビニのプリントアプリでサイズ **2L判**・**フチなし** を選んで印刷。

## 出力

- `out/print_1.jpg` 〜 `out/print_4.jpg`：2L判ちょうど（300dpi で 1500×2102px）
- `out/preview.jpg`：2×2 の確認用プレビュー（番号入り）
- `out/report.json`：各画像の拡大率・切り落とし量の記録

## 設定（`config.json`）

| 項目 | 既定 | 説明 |
|---|---|---|
| `paper` | `2L` | `2L` / `L` / `A4` / `A3` |
| `dpi` | `300` | 印刷解像度 |
| `fit` | `cover` | `cover`=比率を合わせて切り抜き / `contain`=全部入れて余白 |
| `margin_mm` | `0` | プリントで端が数mm切れるお店なら 2〜3 にすると、その分が白フチになり中身が欠けません |

## ローカルで動かす

```bash
pip install pillow
python compose.py
```
