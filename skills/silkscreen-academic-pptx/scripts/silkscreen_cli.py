# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "python-pptx>=1.0.0",
#   "pillow>=10.0.0",
#   "matplotlib>=3.8.0",
#   "numpy>=1.24.0",
#   "pymupdf>=1.24.0",
# ]
# ///
"""
Multi-command CLI for the `silkscreen-academic-pptx` skill.

Subcommands:
  init-assets    Generate warm paper & 45-degree round-dot halftone assets for a palette
  crop-photo     Crop (0% distortion) and optionally 2-ink halftone a divider/context photo
  render-preview Export PPTX -> PDF, per-slide PNGs, and contact sheet (graceful fallback)
  audit          Check slide count, native font whitelist, and image aspect-ratio distortion

All subcommands write structured JSON to --output and print a concise status line.
"""
from __future__ import annotations

import argparse
import io
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys

# Ensure sibling silkscreen_kit is importable regardless of working directory
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from PIL import Image
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.oxml.ns import qn

from silkscreen_kit import (
    FONT_PROFILES,
    PALETTES,
    crop_and_optionally_halftone_photo,
    generate_palette_assets,
)


def write_json_output(data: dict, output_path: str | Path) -> None:
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"Success! Report written to: {out}")


def cmd_init_assets(args: argparse.Namespace) -> dict:
    assets = generate_palette_assets(args.palette, args.assets_dir)
    return {
        "command": "init-assets",
        "status": "ok",
        "palette": args.palette,
        "assets_dir": str(Path(args.assets_dir).resolve()),
        "files": assets,
    }


def cmd_crop_photo(args: argparse.Namespace) -> dict:
    info = crop_and_optionally_halftone_photo(
        input_path=args.input,
        dest_path=args.dest,
        width_in=args.width_in,
        height_in=args.height_in,
        bias=args.bias,
        halftone_palette=args.halftone_palette,
        dot_pitch_px=args.dot_pitch_px,
    )
    return {"command": "crop-photo", "status": "ok", **info}


def _export_pdf_powerpoint_com(pptx_path: Path, pdf_path: Path) -> bool:
    try:
        import win32com.client  # type: ignore
    except ImportError:
        return False

    ppt = None
    try:
        ppt = win32com.client.Dispatch("PowerPoint.Application")
        pres = ppt.Presentations.Open(str(pptx_path.resolve()), ReadOnly=True, Untitled=False, WithWindow=False)
        pres.SaveAs(str(pdf_path.resolve()), 32)  # 32 = ppSaveAsPDF
        pres.Close()
        return pdf_path.exists()
    except Exception as exc:
        print(f"[warn] PowerPoint COM export failed: {exc}", file=sys.stderr)
        return False
    finally:
        if ppt is not None:
            try:
                if ppt.Presentations.Count == 0:
                    ppt.Quit()
            except Exception:
                pass


def _export_pdf_libreoffice(pptx_path: Path, pdf_path: Path) -> bool:
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        return False
    try:
        subprocess.run(
            [soffice, "--headless", "--convert-to", "pdf", "--outdir", str(pdf_path.parent.resolve()), str(pptx_path.resolve())],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=120,
        )
        expected = pdf_path.parent / f"{pptx_path.stem}.pdf"
        if expected.exists() and expected.resolve() != pdf_path.resolve():
            shutil.move(str(expected), str(pdf_path))
        return pdf_path.exists()
    except Exception as exc:
        print(f"[warn] LibreOffice PDF export failed: {exc}", file=sys.stderr)
        return False


def cmd_render_preview(args: argparse.Namespace) -> dict:
    pptx_path = Path(args.pptx).resolve()
    if not pptx_path.exists():
        raise FileNotFoundError(f"PPTX not found: {pptx_path}")

    out_dir = Path(args.out_dir).resolve()
    slides_dir = out_dir / "slides"
    out_dir.mkdir(parents=True, exist_ok=True)
    slides_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = out_dir / f"{pptx_path.stem}.pdf"
    grid_path = out_dir / f"PREVIEW_{pptx_path.stem}.png"

    renderer = None
    if _export_pdf_powerpoint_com(pptx_path, pdf_path):
        renderer = "powerpoint_com"
    elif _export_pdf_libreoffice(pptx_path, pdf_path):
        renderer = "libreoffice"
    else:
        return {
            "command": "render-preview",
            "status": "skipped_no_renderer",
            "pptx": str(pptx_path),
            "notice": "Neither Microsoft PowerPoint COM nor LibreOffice (soffice) was available; PDF preview skipped cleanly.",
        }

    try:
        import pymupdf  # type: ignore
    except ImportError:
        return {
            "command": "render-preview",
            "status": "pdf_only_no_pymupdf",
            "renderer": renderer,
            "pdf": str(pdf_path),
            "notice": "PDF exported successfully, but PyMuPDF is not installed so PNG rendering was skipped.",
        }

    doc = pymupdf.open(str(pdf_path))
    slide_pngs: list[str] = []
    pil_imgs: list[Image.Image] = []
    for idx, page in enumerate(doc, start=1):
        pix = page.get_pixmap(dpi=args.dpi, alpha=False)
        p_out = slides_dir / f"slide_{idx:02d}.png"
        pix.save(str(p_out))
        slide_pngs.append(str(p_out))
        pil_imgs.append(Image.open(p_out))
    doc.close()

    cols = max(1, int(args.cols))
    rows = max(1, math.ceil(len(pil_imgs) / cols))
    tw, th, pad = 640, 360, 16
    grid = Image.new("RGB", (cols * tw + (cols + 1) * pad, rows * th + (rows + 1) * pad), (23, 54, 74))
    for i, im in enumerate(pil_imgs):
        r, c = divmod(i, cols)
        grid.paste(im.resize((tw, th), Image.Resampling.LANCZOS), (pad + c * (tw + pad), pad + r * (th + pad)))
    grid.save(str(grid_path), quality=94)

    return {
        "command": "render-preview",
        "status": "ok",
        "renderer": renderer,
        "pptx": str(pptx_path),
        "pdf": str(pdf_path),
        "contact_sheet": str(grid_path),
        "slide_count": len(slide_pngs),
        "slide_pngs": slide_pngs,
    }


def cmd_audit(args: argparse.Namespace) -> dict:
    pptx_path = Path(args.pptx).resolve()
    if not pptx_path.exists():
        raise FileNotFoundError(f"PPTX not found: {pptx_path}")

    profile = FONT_PROFILES[args.lang]
    prs = Presentation(str(pptx_path))

    fonts_found: set[tuple[str, str]] = set()
    font_violations: list[dict] = []
    ar_issues: list[dict] = []
    empty_slides: list[int] = []
    picture_count = 0

    for si, slide in enumerate(prs.slides, start=1):
        slide_chars = 0
        for sh in slide.shapes:
            if sh.has_text_frame:
                slide_chars += len(sh.text_frame.text.strip())
            if sh.has_table:
                for row in sh.table.rows:
                    for cell in row.cells:
                        slide_chars += len(cell.text.strip())

            for el in sh._element.iter():
                if el.tag == qn("a:latin"):
                    tf = el.get("typeface")
                    if tf and not tf.startswith("+"):
                        fonts_found.add(("latin", tf))
                        if tf not in profile.allowed_latin:
                            font_violations.append({"slide": si, "script": "latin", "typeface": tf})
                elif el.tag == qn("a:ea"):
                    tf = el.get("typeface")
                    if tf and not tf.startswith("+"):
                        fonts_found.add(("ea", tf))
                        if tf not in profile.allowed_ea:
                            font_violations.append({"slide": si, "script": "ea", "typeface": tf})

            if sh.shape_type == MSO_SHAPE_TYPE.PICTURE:
                picture_count += 1
                im = Image.open(io.BytesIO(sh.image.blob))
                nat_ar = im.width / max(im.height, 1)
                ren_ar = sh.width / max(sh.height, 1)
                diff_pct = abs(nat_ar - ren_ar) / nat_ar * 100.0
                if diff_pct > args.max_distortion_pct:
                    ar_issues.append(
                        {
                            "slide": si,
                            "filename": sh.image.filename,
                            "natural_ar": round(nat_ar, 4),
                            "rendered_ar": round(ren_ar, 4),
                            "distortion_pct": round(diff_pct, 2),
                        }
                    )

        if slide_chars == 0:
            empty_slides.append(si)

    # Deduplicate font violations by (slide, script, typeface)
    seen_fv = set()
    uniq_fv = []
    for item in font_violations:
        key = (item["slide"], item["script"], item["typeface"])
        if key not in seen_fv:
            seen_fv.add(key)
            uniq_fv.append(item)

    passed = (len(uniq_fv) == 0) and (len(ar_issues) == 0) and (len(empty_slides) == 0)
    return {
        "command": "audit",
        "status": "pass" if passed else "issues_found",
        "pptx": str(pptx_path),
        "lang_profile": args.lang,
        "slide_count": len(prs.slides),
        "picture_count": picture_count,
        "fonts_found": [{"script": s, "typeface": t} for s, t in sorted(fonts_found)],
        "font_violations": uniq_fv,
        "aspect_ratio_issues": ar_issues,
        "empty_slides": empty_slides,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Silkscreen Academic PPTX CLI utility.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init-assets", help="Generate warm-paper and 45-degree halftone textures.")
    p_init.add_argument("--palette", choices=sorted(PALETTES), required=True, help="Curated silkscreen palette.")
    p_init.add_argument("--assets-dir", required=True, help="Directory to write generated assets.")
    p_init.add_argument("--output", required=True, help="Output JSON report path.")

    p_crop = sub.add_parser("crop-photo", help="Aspect-exact crop and optional 2-ink halftone conversion.")
    p_crop.add_argument("--input", required=True, help="Source image path.")
    p_crop.add_argument("--dest", required=True, help="Destination image path.")
    p_crop.add_argument("--width-in", type=float, required=True, help="Target slide slot width in inches.")
    p_crop.add_argument("--height-in", type=float, required=True, help="Target slide slot height in inches.")
    p_crop.add_argument("--bias", type=float, default=0.5, help="Crop bias 0.0 (left/top) to 1.0 (right/bottom).")
    p_crop.add_argument(
        "--halftone-palette", choices=sorted(PALETTES), default=None,
        help="Optional 2-ink silkscreen halftone palette to apply.",
    )
    p_crop.add_argument("--dot-pitch-px", type=int, default=10, help="Halftone dot pitch in pixels (default 10).")
    p_crop.add_argument("--output", required=True, help="Output JSON report path.")

    p_ren = sub.add_parser("render-preview", help="Export PPTX to PDF, slide PNGs, and contact sheet.")
    p_ren.add_argument("--pptx", required=True, help="Input PPTX path.")
    p_ren.add_argument("--out-dir", required=True, help="Directory for PDF, slides/, and contact sheet.")
    p_ren.add_argument("--dpi", type=int, default=150, help="PNG render DPI (default 150).")
    p_ren.add_argument("--cols", type=int, default=3, help="Contact sheet columns (default 3).")
    p_ren.add_argument("--output", required=True, help="Output JSON report path.")

    p_aud = sub.add_parser("audit", help="Audit PPTX for native fonts, image aspect distortion, and empty slides.")
    p_aud.add_argument("--pptx", required=True, help="Input PPTX path.")
    p_aud.add_argument("--lang", choices=sorted(FONT_PROFILES), required=True, help="Language font profile.")
    p_aud.add_argument("--max-distortion-pct", type=float, default=3.0, help="Allowed image aspect-ratio error %.")
    p_aud.add_argument("--output", required=True, help="Output JSON report path.")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    try:
        if args.command == "init-assets":
            data = cmd_init_assets(args)
        elif args.command == "crop-photo":
            data = cmd_crop_photo(args)
        elif args.command == "render-preview":
            data = cmd_render_preview(args)
        elif args.command == "audit":
            data = cmd_audit(args)
        else:
            raise ValueError(f"Unknown command: {args.command}")
        write_json_output(data, args.output)
    except Exception as exc:
        print(f"Error ({args.command}): {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
