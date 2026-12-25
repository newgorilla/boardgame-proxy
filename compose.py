#!/usr/bin/env python3
"""4枚の画像を 2×2 に並べ、1 枚の 2L 判印刷用画像にまとめるスクリプト。

images/ に 1, 2, 3, 4 の名前で画像を置くと、config.json の variants ごとに
out/print_<id>.jpg を出力する。配置は 1=左上, 2=右上, 3=左下, 4=右下。
四辺の余白は variant ごとに left/right/top/bottom(mm) で指定。
中央で切るカッターで切る前提のため、中央の切れ目は余白なし（左右・上下とも
同じ幅を両側に入れるので、用紙の中央＝カードの境目になる）。
"""
import json
import re
from pathlib import Path
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent
CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))

PAPERS_MM = {
    "2L": (127.0, 178.0),
    "L": (89.0, 127.0),
    "A4": (210.0, 297.0),
    "A3": (297.0, 420.0),
}
EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}
POSITIONS = [(0, 0), (1, 0), (0, 1), (1, 1)]  # 左上, 右上, 左下, 右下
POS_LABELS = ["左上", "右上", "左下", "右下"]


def natural_key(p: Path):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", p.stem)]


def mm_to_px(mm: float, dpi: int) -> int:
    return max(1, round(mm / 25.4 * dpi))


def compose_variant(page_w_mm, page_h_mm, dpi, fit, bg, quality, files, variant, out_dir):
    W, H = mm_to_px(page_w_mm, dpi), mm_to_px(page_h_mm, dpi)
    l = mm_to_px(float(variant.get("left", 0)), dpi)
    r = mm_to_px(float(variant.get("right", 0)), dpi)
    t = mm_to_px(float(variant.get("top", 0)), dpi)
    b = mm_to_px(float(variant.get("bottom", 0)), dpi)
    cw, ch = W - l - r, H - t - b
    if cw <= 0 or ch <= 0:
        raise SystemExit(f"余白が大きすぎます: {variant}")
    cell_w, cell_h = cw // 2, ch // 2
    cell_w2, cell_h2 = cw - cell_w, ch - cell_h

    page = Image.new("RGB", (W, H), bg)
    quads = []
    for i, (path, (gx, gy)) in enumerate(zip(files, POSITIONS), start=1):
        tw = cell_w if gx == 0 else cell_w2
        th = cell_h if gy == 0 else cell_h2
        with Image.open(path) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            iw, ih = im.size
            if fit == "contain":
                canvas = Image.new("RGB", (tw, th), bg)
                scale = min(tw / iw, th / ih)
                nw, nh = max(1, round(iw * scale)), max(1, round(ih * scale))
                resized = im.resize((nw, nh), Image.LANCZOS)
                canvas.paste(resized, ((tw - nw) // 2, (th - nh) // 2))
                cell = canvas
                crop = None
            else:  # cover: 中央を基準にマス比率へ切り抜き
                target_ratio = tw / th
                src_ratio = iw / ih
                if src_ratio > target_ratio:
                    new_w = round(ih * target_ratio)
                    left = (iw - new_w) // 2
                    box = (left, 0, left + new_w, ih)
                else:
                    new_h = round(iw / target_ratio)
                    top = (ih - new_h) // 2
                    box = (0, top, iw, top + new_h)
                cell = im.crop(box).resize((tw, th), Image.LANCZOS)
                crop = {
                    "left_mm": round(box[0] / iw * (page_w_mm / 2), 1),
                    "top_mm": round(box[1] / ih * (page_h_mm / 2), 1),
                    "right_mm": round((iw - box[2]) / iw * (page_w_mm / 2), 1),
                    "bottom_mm": round((ih - box[3]) / ih * (page_h_mm / 2), 1),
                }
        x = l + (0 if gx == 0 else cell_w)
        y = t + (0 if gy == 0 else cell_h)
        page.paste(cell, (x, y))
        upscale = round(max(tw / iw, th / ih), 2)
        quads.append({
            "index": i, "position": POS_LABELS[i - 1], "source": path.name,
            "source_px": [iw, ih], "scale": upscale, "upscaled": upscale > 1.5,
            "crop_if_cover": crop, "cell_px": [tw, th],
            "card_mm": [round(tw / dpi * 25.4, 1), round(th / dpi * 25.4, 1)],
        })

    out_name = f"print_{variant['id']}.jpg"
    page.save(out_dir / out_name, "JPEG", quality=quality, subsampling=0, dpi=(dpi, dpi))
    pw = 700
    page.resize((pw, round(pw * H / W)), Image.LANCZOS).save(
        out_dir / f"preview_{variant['id']}.jpg", "JPEG", quality=88)

    return {
        "id": variant["id"],
        "label": variant.get("label", ""),
        "paper": "2L",
        "paper_mm": [page_w_mm, page_h_mm],
        "dpi": dpi,
        "output_px": [W, H],
        "margins_mm": {"left": variant.get("left", 0), "right": variant.get("right", 0),
                       "top": variant.get("top", 0), "bottom": variant.get("bottom", 0)},
        "card_mm": quads[0]["card_mm"],
        "output": out_name,
        "preview": f"preview_{variant['id']}.jpg",
        "quadrants": quads,
    }


def main():
    paper = CFG.get("paper", "2L")
    if paper not in PAPERS_MM:
        raise SystemExit(f"config.json の paper が不明です: {paper}")
    w_mm, h_mm = PAPERS_MM[paper]
    dpi = int(CFG.get("dpi", 300))
    fit = CFG.get("fit", "cover")
    bg = CFG.get("background", "#ffffff")
    quality = int(CFG.get("jpeg_quality", 95))

    src_dir = ROOT / "images"
    files = sorted(
        [p for p in src_dir.iterdir() if p.is_file() and p.suffix.lower() in EXTS],
        key=natural_key,
    )
    if len(files) != 4:
        print(f"images/ に画像を 4 枚置いてください（いま {len(files)} 枚）: "
              + ", ".join(p.name for p in files))
        return

    out_dir = ROOT / "out"
    out_dir.mkdir(exist_ok=True)
    variants = CFG.get("variants") or [{"id": "main", "left": 0, "right": 0, "top": 0, "bottom": 0}]

    results = []
    for v in variants:
        rep = compose_variant(w_mm, h_mm, dpi, fit, bg, quality, files, v, out_dir)
        results.append(rep)
        print(f"{v['id']}: 余白 {rep['margins_mm']} -> カード {rep['card_mm'][0]}x{rep['card_mm'][1]}mm  ({rep['output']})")

    report = {
        "paper": paper, "paper_mm": [w_mm, h_mm], "dpi": dpi,
        "layout": "2x2", "variants": results,
    }
    (out_dir / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    # 旧形式の出力を片付ける
    keep = set()
    for r in results:
        keep.add(r["output"]); keep.add(r["preview"])
    for f in out_dir.iterdir():
        if f.suffix.lower() == ".jpg" and f.name not in keep:
            f.unlink(); print("removed old", f.name)


if __name__ == "__main__":
    main()
