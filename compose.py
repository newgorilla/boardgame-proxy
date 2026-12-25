#!/usr/bin/env python3
"""4枚の画像を 2×2 に並べ、1 枚の 2L 判印刷用画像にまとめるスクリプト。

images/ に 1, 2, 3, 4 の名前で画像を置くと、
out/print.jpg に 2L判ちょうど（300dpi で 1500×2102px）の 1 枚の画像を出力する。
配置は 1=左上, 2=右上, 3=左下, 4=右下。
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


def main():
    paper = CFG.get("paper", "2L")
    if paper not in PAPERS_MM:
        raise SystemExit(f"config.json の paper が不明です: {paper}")
    w_mm, h_mm = PAPERS_MM[paper]
    dpi = int(CFG.get("dpi", 300))
    fit = CFG.get("fit", "cover")
    margin_mm = float(CFG.get("margin_mm", 0))
    bg = CFG.get("background", "#ffffff")
    quality = int(CFG.get("jpeg_quality", 95))

    W, H = mm_to_px(w_mm, dpi), mm_to_px(h_mm, dpi)
    margin = mm_to_px(margin_mm, dpi) if margin_mm > 0 else 0
    cw, ch = W - margin * 2, H - margin * 2
    if cw <= 0 or ch <= 0:
        raise SystemExit("margin_mm が大きすぎます")

    cell_w, cell_h = cw // 2, ch // 2
    cell_w2, cell_h2 = cw - cell_w, ch - cell_h  # 端数は右列/下段に入れる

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
    report = {
        "paper": paper,
        "paper_mm": [w_mm, h_mm],
        "dpi": dpi,
        "output_px": [W, H],
        "content_px": [cw, ch],
        "cell_px": [cell_w, cell_h],
        "margin_mm": margin_mm,
        "layout": "2x2",
        "output": "print.jpg",
        "quadrants": [],
    }

    page = Image.new("RGB", (W, H), bg)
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
                # マスの各辺で何 mm 分が切り落とされるかの目安
                crop = {
                    "left_mm": round(box[0] / iw * (w_mm / 2), 1),
                    "top_mm": round(box[1] / ih * (h_mm / 2), 1),
                    "right_mm": round((iw - box[2]) / iw * (w_mm / 2), 1),
                    "bottom_mm": round((ih - box[3]) / ih * (h_mm / 2), 1),
                }
        x = margin + (0 if gx == 0 else cell_w)
        y = margin + (0 if gy == 0 else cell_h)
        page.paste(cell, (x, y))
        upscale = round(max(tw / iw, th / ih), 2)
        report["quadrants"].append({
            "index": i,
            "position": POS_LABELS[i - 1],
            "source": path.name,
            "source_px": [iw, ih],
            "scale": upscale,
            "upscaled": upscale > 1.5,
            "crop_if_cover": crop,
        })
        print(f"{path.name} -> {POS_LABELS[i - 1]} ({x},{y}) {tw}x{th}px  scale={upscale}x")

    out_path = out_dir / "print.jpg"
    page.save(out_path, "JPEG", quality=quality, subsampling=0, dpi=(dpi, dpi))
    # 確認用の小さめプレビュー
    pw = 700
    ph = round(pw * H / W)
    page.resize((pw, ph), Image.LANCZOS).save(out_dir / "preview.jpg", "JPEG", quality=88)

    # 旧（1枚ずつ別ページ）の出力が残っていれば片付ける
    for old in ["print_1.jpg", "print_2.jpg", "print_3.jpg", "print_4.jpg"]:
        p = out_dir / old
        if p.exists():
            p.unlink()
            print(f"removed old {old}")

    (out_dir / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"done: {out_path}  {W}x{H}px")


if __name__ == "__main__":
    main()
