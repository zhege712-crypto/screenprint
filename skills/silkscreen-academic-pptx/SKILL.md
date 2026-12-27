---
name: silkscreen-academic-pptx
description: >-
  Build restrained silkscreen-printmaking and editorial-style academic
  presentation decks (.pptx) with python-pptx and matplotlib. Supports Chinese,
  English, and bilingual slides with zero institutional lock-in, three curated
  2-ink + 1-accent palettes on warm cotton paper, procedural isotropic
  45-degree round-dot halftone textures (dividers, tables, native PowerPoint
  charts, diagrams, certificate mats), Office/WPS native typography,
  zero-distortion photo/certificate mounting, and optional PDF preview export
  and automated deck auditing. Use when designing, generating, or restyling an
  academic talk, thesis defense, lab seminar, or research summary PPTX in a
  refined editorial or printmaking style.
---

# Silkscreen Academic PPTX

## Overview

A school-agnostic, bilingual (Chinese & English) design and engineering toolkit
for building academic presentations in a **restrained silkscreen printmaking +
editorial layout** aesthetic:

- **Warm cotton paper (`#FBF6EE`)** with disciplined **2 main inks (~85% / ~12%)
  + 1 rare accent (~3%)** across 3 selectable presets (`slate-teal`,
  `forest-ochre`, `indigo-vermilion`).
- **Authentic isotropic 45°-staggered round-dot halftones** spanning dividers,
  table headers, native editable PowerPoint charts, `matplotlib` diagrams,
  framed print/certificate offset mats, and optional 2-ink halftoned photos.
- **100% Office / WPS native typography** (`STZhongsong + Georgia` and
  `DengXian + Bahnschrift` for Chinese/bilingual; `Georgia + Bahnschrift` for
  English).
- **Zero-distortion visual mounting** (exact aspect-ratio cropping for photos,
  automatic aspect-locked gallery framing for certificates/figures) plus
  graceful fallbacks when files are locked or renderers are absent.

Read [visual_system.md](./references/visual_system.md) for palette specs, grid
geometry, anti-patterns, and slide rhythm archetypes, and
[typography_and_charts.md](./references/typography_and_charts.md) for font
stacks and native PowerPoint halftone chart rules.

## Dependencies

- **`uv`** (optional, recommended when running scripts in clean environments):
  Both scripts carry PEP 723 inline dependency headers (`python-pptx`,
  `pillow`, `matplotlib`, `numpy`, `pymupdf`), so they run via `uv run
  scripts/silkscreen_cli.py ...` when `uv` is available, or directly with an
  existing Python interpreter that has those packages installed.
- **Optional PDF Preview Renderer** (`render-preview` only): Microsoft
  PowerPoint COM (`pywin32` on Windows) or LibreOffice (`soffice`). If neither
  is available, `render-preview` degrades gracefully with a clear notice.

## Quick Start

```bash
# Replace <skill-dir> with the installed path of silkscreen-academic-pptx

# 1. Generate procedural warm-paper & 45-degree halftone assets for a palette
uv run <skill-dir>/scripts/silkscreen_cli.py \
  init-assets --palette slate-teal --assets-dir ./assets --output ./init_report.json

# 2. (Optional) Exact-crop and 2-ink halftone a divider photograph for a 6.666 x 5.750 in slot
uv run <skill-dir>/scripts/silkscreen_cli.py \
  crop-photo --input ./raw_road.jpg --dest ./assets/divider_road.jpg \
  --width-in 6.666 --height-in 5.750 --bias 0.35 --halftone-palette slate-teal \
  --output ./crop_report.json

# 3. Build your deck in Python by importing <skill-dir>/scripts/silkscreen_kit.py (SilkscreenDeck + draw_halftone_rect)

# 4. (Optional) Export PDF + per-slide PNGs + contact sheet for visual review
uv run <skill-dir>/scripts/silkscreen_cli.py \
  render-preview --pptx ./deck.pptx --out-dir ./preview --dpi 150 --output ./render_report.json

# 5. Audit fonts, image aspect ratios, and slide integrity
uv run <skill-dir>/scripts/silkscreen_cli.py \
  audit --pptx ./deck.pptx --lang zh --max-distortion-pct 3.0 --output ./audit_report.json
```

*(If `uv` is not installed on the current machine, substitute your Python
executable that has `python-pptx`, `pillow`, `matplotlib`, `numpy`, and
`pymupdf` installed.)*

## Utility Scripts

### 1. CLI Tool: [silkscreen_cli.py](./scripts/silkscreen_cli.py)

Every subcommand writes structured JSON to `--output` and prints a concise
status line to stdout.

- **`init-assets`**: Synthesize `paper_texture.jpg`, `tile_primary_dark.jpg`,
  `tile_primary.jpg`, `tile_secondary.jpg`, `tile_accent.jpg`,
  `tile_neutral.jpg`, and `tile_linen_halftone.jpg` for `--palette`
  (`slate-teal`, `forest-ochre`, or `indigo-vermilion`).
- **`crop-photo`**: Crop a photo to exact `--width-in` × `--height-in` ratio
  (0.0% stretch) with `--bias` (`0.0` = keep left/top, `0.5` = center,
  `1.0` = keep right/bottom) and optional `--halftone-palette` 2-ink screenprint
  conversion.
- **`render-preview`**: Export `.pptx` → `.pdf`, per-slide PNGs, and a 3-column
  contact sheet (`PREVIEW_all.png`) via PowerPoint COM (Windows) or LibreOffice
  `soffice`. Gracefully reports `"status": "skipped_no_renderer"` if neither is
  present.
- **`audit`**: Verify slide count, native font whitelist compliance (`--lang`
  `zh | en | bilingual`), and embedded picture aspect-ratio distortion
  (`--max-distortion-pct`, default `3.0`).

### 2. Importable Library: [silkscreen_kit.py](./scripts/silkscreen_kit.py)

Add `scripts/` to `sys.path` in a deck build script to import:

- **`PALETTES`** / **`FONT_PROFILES`** — Color tokens and native Office/WPS font
  pairings for `slate-teal`, `forest-ochre`, and `indigo-vermilion`.
- **`draw_halftone_rect(ax, x, y, w, h, ...)`** — Physical-inch isotropic
  45°-staggered round-dot halftone fill for `matplotlib` diagrams, schematics,
  and timing bars (round dots stay circular on any axis aspect ratio).
- **`SilkscreenDeck(palette, lang, assets_dir, total_slides)`** — High-level
  `python-pptx` builder:
  - `add_chrome(...)` — Header/footer bands with optional `left_logo` (omitted
    cleanly if `None` or missing) and right metadata.
  - `add_title(...)` / `add_footnote(...)` / `add_textbox(...)` / `add_rich_para(...)`.
  - `add_divider_slide(...)` — Dark halftone plate left + cropped photo OR
    sculptural oversized numeral right (falls back cleanly to numeral if photo
    is missing).
  - `add_gallery_framed_print(...)` — Warm-linen halftone offset mat + crisp
    frame that auto-fits any image at 0.0% distortion.
  - `add_styled_table(...)` — Halftone header cells + hairline borders + subtle
    alternating row tints.
  - `apply_chart_series_tile(...)` / `insert_chart_dpt(...)` /
    `style_chart_axis(...)` / `clear_chart_backgrounds(...)` /
    `style_series_datalabels(...)` — Native editable PowerPoint charts with
    silkscreen halftone bars.
  - `safe_save(path)` — Automatically saves as `*_v2.pptx`, `*_v3.pptx`, … when
    the target file is locked by WPS/PowerPoint, returning `(saved_path, bumped,
    warnings)`.

## Recommended Workflow

1. **Pick Palette & Language**: Select `slate-teal` (default), `forest-ochre`,
   or `indigo-vermilion`, and `zh`, `en`, or `bilingual`.
2. **Initialize Assets**: Run `silkscreen_cli.py init-assets`. If using context
   photos on section dividers, run `crop-photo` to lock aspect ratio (`6.666 ×
   5.750 in`) and optionally halftone them; always retain source attribution and
   mark non-experimental reference photos clearly.
3. **Design Slide Rhythm**: Alternate slide archetypes from
   [visual_system.md](./references/visual_system.md) (never repeat identical
   3-card or 4-card layouts across consecutive slides). Place diagrams, charts,
   and tables directly on bare warm paper—no boxed containers behind prose.
4. **Generate Diagrams & Deck**: Use `draw_halftone_rect` in `matplotlib`
   figures and `SilkscreenDeck` in `python-pptx`; save via `deck.safe_save(...)`.
5. **Audit & Visually Inspect**: Run `audit` and (when available)
   `render-preview`, then inspect the contact sheet and key dense slides to fix
   any orphan line wraps, crowding, or alignment drift before delivery.

## Error Handling & Graceful Degradation

- **Locked `.pptx` (`PermissionError`)**: Never terminate the user's PowerPoint
  or WPS window; `safe_save()` bumps `_v2`, `_v3`, … and reports the new path.
- **Missing optional logo**: Omit logo silently without drawing a placeholder.
- **Missing divider photo**: Log a warning and fall back to a sculptural numeral
  divider (`01`, `02`, …).
- **No PDF renderer installed**: Skip preview export cleanly and report
  `"status": "skipped_no_renderer"` while still completing `audit`.

## Common Mistakes

1. **Stretched halftone dots**: Placing an uncropped 4:3 photo into a `6.666 ×
   5.750` divider panel stretches circular dots into ~13% ellipses. Always run
   `crop-photo` first and verify `aspect_ratio_issues == []` in `audit`.
2. **Color bloat & decorative clutter**: Avoid 4-color swatch blocks, rounded
   cards, drop shadows, gradients, sacred geometry, or ghost watermarks. Keep
   the rare accent color (`~3%`) strictly for one focal takeaway or honor per
   slide.
3. **Non-native fonts**: Avoid third-party web fonts that silently substitute in
   WPS or Windows Office. Stick to the verified stacks in
   [typography_and_charts.md](./references/typography_and_charts.md).
4. **Axis-distorted matplotlib dots**: Drawing scatter dots with equal data
   steps (`dx == dy`) on a non-square axis creates oval dot grids. Always use
   `draw_halftone_rect` from `silkscreen_kit.py`, which computes spacing in
   physical inches.
