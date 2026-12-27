# Typography, Halftone Textures & Native PowerPoint Charts

## 1. Office / WPS Native Font Stacks

Every text run MUST explicitly set `a:latin`, `a:ea`, and `a:cs` typefaces in
DrawingML XML (`SilkscreenDeck.set_run_font` handles this automatically) so
Microsoft Office and WPS Office render identically with zero silent fallback.

| Profile (`--lang`) | Role | East Asian (`a:ea`) | Latin (`a:latin` / `a:cs`) |
| :--- | :--- | :--- | :--- |
| **`zh`** / **`bilingual`** | Display titles, divider titles, hero Chinese, closing | `STZhongsong` (华文中宋) | `Georgia` |
| **`zh`** / **`bilingual`** | Body, tables, charts, labels, big numerals | `DengXian` (等线) | `Bahnschrift` |
| **`en`** | Display titles, divider titles, closing | `Georgia` | `Georgia` |
| **`en`** | Body, tables, charts, labels, big numerals | `Bahnschrift` | `Bahnschrift` |

### Typographic Scale
- **Cover Title**: `38–42 pt` bold Display (`line_mult=1.22–1.25`)
- **Divider Title**: `40–44 pt` bold Display (`line_mult=1.18–1.22`)
- **Slide Title**: `28–30 pt` bold Display (target 1 clean line, no wrap)
- **Hero Metric / Numeral**: `42–82 pt` bold Body-Latin (`Bahnschrift`);
  Divider right numeral `148 pt`
- **Section Subhead / Rail Heading**: `18–22 pt` bold
- **Body / Table Cells**: `13.8–16 pt` regular (`line_mult=1.25–1.38`)
- **Footnotes / Data Provenance**: `11.5 pt` muted slate
- **Header / Footer Chrome**: `9.0–11.5 pt` ice tint on primary dark band

## 2. Native Editable PowerPoint Charts with Silkscreen Halftones

Always build standard bar/column charts as **native PowerPoint charts** (not
baked static images) so presenters can edit numbers directly in PowerPoint or
WPS, while tiling each bar series with a genuine 45° round-dot halftone image:

1. **Clear chart & plotArea fills/borders** (`clear_chart_backgrounds`) so the
   chart floats seamlessly on the `#FBF6EE` warm paper canvas.
2. **Use calm tonal series progressions**:
   - 3-series comparison: `tile_neutral.jpg` → `tile_secondary.jpg` →
     `tile_primary.jpg` (avoid loud rainbow series).
   - Highlighting 1 bar in a single-series chart: set per-point `c:dPt` tiles
     via `insert_chart_dpt`.
3. **Tile without stretching**: Embed the 960×960 tile via `a:blipFill` +
   `<a:tile tx="0" ty="0" sx="100000" sy="100000" flip="none" algn="tl"/>` on
   `c:ser/c:spPr` (or `c:dPt/c:spPr`). Never use stretched picture fills.
4. **Match axis typography**: Set `c:txPr` with `a:latin` (`Bahnschrift`) and
   `a:ea` (`DengXian`) so axis tick labels and data labels match slide copy.

## 3. Physical-Inch Isotropic Halftones in `matplotlib` Diagrams

When creating schematics, flowcharts, vehicle/hardware icons, or timing strips
in `matplotlib`:

- Set `fig.patch.set_facecolor(palette.paper)` and `ax.set_facecolor(palette.paper)`
  so embedded 300 DPI PNGs blend invisibly into the slide paper.
- Call `draw_halftone_rect(ax, x, y, w, h, facecolor=..., dot_color=..., dot_alpha=..., dot_pitch_in=0.058)`
  from `silkscreen_kit.py`. Because it converts `dot_pitch_in` from physical
  inches to data coordinates using `(figwidth * bbox.width)` and
  `(figheight * bbox.height)`, the 45°-staggered round dots stay **100%
  circular and evenly spaced** regardless of whether `xlim` is `[0, 256]` and
  `ylim` is `[-0.5, 2.7]`.
- Place solid crisp text backplates (`bbox=dict(boxstyle="square,pad=0.08",
  facecolor=bar_color, edgecolor="none")`) behind text sitting inside a
  halftoned bar so labels remain razor-sharp.
- Match the `matplotlib` font stack to the deck:
  `plt.rcParams["font.sans-serif"] = ["DengXian", "Microsoft YaHei", "Arial", "DejaVu Sans"]`
  (or `["Bahnschrift", "Arial", "DejaVu Sans"]` for English-only decks).
