#!/usr/bin/env python3
"""4枚の画像を 2×2 に並べ、コンビニの写真プリント（2L判）用に
正確なサイズのファイルを作るスクリプト。

images/ に 1, 2, 3, 4 の名前（または左上・右上・左下・右下）で画像を置くと、
out/ に 2L判ちょうどの 4 枚（print_1〜4.jpg）と、並べた確認用プレビュー
（preview.jpg）を出力する。
"""
import json
import re
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps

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
        "margin_mm": margin_mm,
        "quadrants": [],
    }
    cells = []
    for i, (path, (gx, gy)) in enumerate(zip(files, POSITIONS), start=1):
        with Image.open(path) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            iw, ih = im.size
            if fit == "contain":
                canvas = Image.new("RGB", (cw, ch), bg)
                scale = min(cw / iw, ch / ih)
                nw, nh = max(1, round(iw * scale)), max(1, round(ih * scale))
                resized = im.resize((nw, nh), Image.LANCZOS)
                canvas.paste(resized, ((cw - nw) // 2, (ch - nh) // 2))
                cell = canvas
                crop = None
            else:  # cover: 中央を基準に用紙比率へ切り抜き
                target_ratio = cw / ch
                src_ratio = iw / ih
                if src_ratio > target_ratio:
                    new_w = round(ih * target_ratio)
                    left = (iw - new_w) // 2
                    box = (left, 0, left + new_w, ih)
                else:
                    new_h = round(iw / target_ratio)
                    top = (ih - new_h) // 2
                    box = (0, top, iw, top + new_h)
                cell = im.crop(box).resize((cw, ch), Image.LANCZOS)
                # 用紙の各辺で何 mm 分が切り落とされるかの目安
                crop = {
                    "left_mm": round(box[0] / iw * w_mm, 1),
                    "top_mm": round(box[1] / ih * h_mm, 1),
                    "right_mm": round((iw - box[2]) / iw * w_mm, 1),
                    "bottom_mm": round((ih - box[3]) / ih * h_mm, 1),
                }
        page = Image.new("RGB", (W, H), bg)
        page.paste(cell, (margin, margin))
        out_path = out_dir / f"print_{i}.jpg"
        page.save(out_path, "JPEG", quality=quality, subsampling=0, dpi=(dpi, dpi))
        cells.append(cell)
        upscale = round(max(cw / iw, ch / ih), 2)
        report["quadrants"].append({
            "index": i,
            "position": ["左上", "右上", "左下", "右下"][i - 1],
            "source": path.name,
            "source_px": [iw, ih],
            "scale": upscale,
            "upscaled": upscale > 1.5,
            "crop_if_cover": crop,
            "output": out_path.name,
        })
        note = "（拡大）" if upscale > 1.5 else ""
        print(f"{path.name} -> {out_path.name}  {W}x{H}px  scale={upscale}x {note}")

    # 確認用プレビュー（2×2 に並べ、順番の番号を左上に薄く添える）
    pw, ph = 600, round(600 * ch / cw)
    preview = Image.new("RGB", (pw * 2 + 4, ph * 2 + 4), "#222222")
    draw = ImageDraw.Draw(preview)
    for i, (cell, (gx, gy)) in enumerate(zip(cells, POSITIONS)):
        thumb = cell.resize((pw, ph), Image.LANCZOS)
        x, y = gx * (pw + 4), gy * (ph + 4)
        preview.paste(thumb, (x, y))
        draw.rectangle([x + 8, y + 8, x + 58, y + 58], fill="#000000")
        draw.text((x + 26, y + 20), str(i + 1), fill="#ffffff")
    preview.save(out_dir / "preview.jpg", "JPEG", quality=88)

    (out_dir / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"done: {out_dir}  (preview.jpg, print_1..4.jpg, report.json)")


if __name__ == "__main__":
    main()
