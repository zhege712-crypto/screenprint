# Visual System & Editorial Slide Grammar

## 1. Curated Silkscreen Palettes

Every deck uses **warm cotton paper (`#FBF6EE`)** as its canvas and obeys a
disciplined ink proportion:

- **~85% Primary Ink + Neutral Slate** (structure, header/footer bands, display
  titles, body text, hairline borders)
- **~12% Secondary Ink** (title pip, key chart series, positive focal callouts,
  section numerals)
- **~3% Rare Accent** (single focal takeaway, key caveat, or award highlight—do
  not splash accent color across every slide)

### Palette A: `slate-teal` *(Default — Robotics, Control, CS, Engineering)*
- Paper: `#FBF6EE` | Row Tint: `#F3F6F7` | Hairline Border: `#D9E1E5`
- Primary: Deep Slate-Navy `#17364A` | Divider Dark Plate: `#142F40`
- Secondary: Mineral Teal `#1B6B75`
- Rare Accent: Muted Terracotta `#C4622D`
- Neutral Slate: `#52636D` | Muted Caption: `#74848E` | Ice Text on Dark: `#DDEBEF`
- Divider Eyebrow Gold: `#E8C267` | Sculptural Numeral: `#2B556B`

### Palette B: `forest-ochre` *(Life Sciences, Ecology, Materials, Energy)*
- Paper: `#FBF6EE` | Row Tint: `#F2F6F4` | Hairline Border: `#D7E1DC`
- Primary: Deep Pine `#193A2E` | Divider Dark Plate: `#143026`
- Secondary: Sage Teal `#2B6D62`
- Rare Accent: Warm Ochre `#C27A2C`
- Neutral Slate: `#51635C` | Muted Caption: `#75867F` | Ice Text on Dark: `#DFECE6`
- Divider Eyebrow Gold: `#E6C978` | Sculptural Numeral: `#2D5849`

### Palette C: `indigo-vermilion` *(Physics, Math, Design, Policy, Humanities)*
- Paper: `#FBF6EE` | Row Tint: `#F3F5F8` | Hairline Border: `#D9DFE7`
- Primary: Prussian Indigo `#1C2B4B` | Divider Dark Plate: `#16223C`
- Secondary: Steel Slate `#496580`
- Rare Accent: Muted Vermilion `#B84A39`
- Neutral Slate: `#555E6E` | Muted Caption: `#788190` | Ice Text on Dark: `#E1E7F1`
- Divider Eyebrow Gold: `#E8C776` | Sculptural Numeral: `#344B73`

## 2. 16:9 Editorial Grid Geometry (`13.333 × 7.500 in`)

| Zone | Coordinates (`in`) | Purpose |
| :--- | :--- | :--- |
| Header band (content) | `x=0, y=0, w=13.333, h=0.875` | Primary ink fill; optional left logo (`x=0.667, y=0.167, h<=0.54`), centered section tag, right affiliation/context + thin vertical secondary pip (`x=12.625`) |
| Header band (divider) | `x=0, y=0, w=13.333, h=1.104` | Slightly taller header framing the split divider plate |
| Title bar | Pip `x=0.425, y=1.055, w=0.048, h=0.41`; Title `x=0.667, y=0.945, w=12.00, h=0.64` | Single-line crisp title (`29.5 pt` display font) |
| Safe content canvas | `x ∈ [0.667, 12.667]`, `y ∈ [1.72, 6.56]` | 12.00 in usable width; keep generous negative space (`≥30%` open paper) |
| Footnote strip | `x=0.667, y=6.68, w=12.00, h=0.30` | `11.5 pt` muted caption for data provenance or parameters |
| Divider photo-context bar | `x=0, y=6.854, w=13.333, h=0.233` | Subtle neutral strip carrying non-experimental reference-photo label |
| Footer band | `x=0, y=7.087, w=13.333, h=0.413` | Presenter/context left, optional photo license credit center-right, slide index `n / N` right |

## 3. Slide Archetypes (Alternate to Create Editorial Rhythm)

Never repeat the same layout across 3 consecutive slides. Mix from these proven
printmaking archetypes:

1. **Cover**: Textured warm paper + left-aligned display title with a short
   accent vertical bar + quiet hairline divider + presenter metadata + optional
   minimalist line-and-dot visual on the right.
2. **Monograph Outline**: Pure typography on open paper—numbered rows (`01`–`04`)
   separated by whisper-thin hairlines, zero decorative boxes.
3. **Section Divider (Photo)**: Left dark halftone plate (`6.667 × 5.750 in`)
   with gold eyebrow, display title, lead line, and 3 tapering secondary rules +
   right `6.666 × 5.750 in` aspect-locked 2-ink halftoned reference photo (with
   source/license attribution).
4. **Section Divider (Numeral)**: Same left dark halftone plate + right giant
   sculptural numeral (`148 pt`) over a centered short hairline and concise
   keyword caption.
5. **Schematic + 3-Point Editorial Rail**: Left 300 DPI `matplotlib` halftone
   diagram (`~7.2 in` wide) + right column with 3 hairline-separated numbered
   takeaways on bare paper.
6. **Chart + Table Split**: Left native editable PowerPoint halftone chart +
   right compact halftone-headed table + bottom hairline-separated summary pair.
7. **Sculptural Number + Strip Diagram**: Left giant focal metric (`54–82 pt`)
   + secondary KPI + vertical hairline + right horizontal timing/comparison
   strip + single full-width bottom takeaway line.
8. **Gallery Framed Print**: Left official certificate or key figure mounted on
   a white frame with a `0.10 in` warm-linen halftone offset mat (0% distortion)
   + right editorial hierarchy.
9. **Bare-Paper Ledger**: 3–4 horizontal bands separated by hairlines, each led
   by a narrow `0.095 in` halftone color bar + category title + right details.
10. **Two-Column Synthesis & Minimal Closing**: Open-paper numbered takeaways
    left + limitations & next steps right; closing slide centered with a single
    accent thank-you line and razor-thin hairline rule.

## 4. Strict Anti-Patterns (Never Use)

- Rounded rectangular cards behind body text or bullet lists
- Drop shadows, 3D bevels, glossy fills, or linear/radial gradients
- Pastel pill badges, circular numbered icon bubbles, or emoji/clipart clutter
- Sacred-geometry ornaments, ghost background watermarks, or 4-color swatch stamps
- Stretched images (`>3%` aspect-ratio deviation) or unattributed web photos
