# silkscreen-academic-pptx

Standalone, school-agnostic academic presentation skill in a restrained **silkscreen printmaking + editorial** aesthetic, powered by `python-pptx` and `matplotlib`.

Unlike `screenprint` (full OOXML animation/video production engine), `silkscreen-academic-pptx` focuses on **zero-dependency procedural deck authoring from scratch**: generate warm cotton paper and isotropic 45°-staggered round-dot halftone tiles on the fly, build native Office/WPS-safe Chinese, English, or bilingual slides with 3 curated 2-ink + 1-accent palettes, optionally render PDF/PNG previews, and audit fonts & image aspect ratios.

## Structure

```text
skills/silkscreen-academic-pptx/
├── SKILL.md                           # Main trigger, workflow, CLI reference, graceful fallbacks
├── README.md                          # Overview & quick installation guide
├── agents/openai.yaml                 # Agent UI display metadata
├── references/
│   ├── visual_system.md               # 3 curated palettes, 16:9 grid, archetypes, anti-patterns
│   └── typography_and_charts.md       # Native Office/WPS CN/EN fonts & halftone chart recipes
└── scripts/
    ├── silkscreen_cli.py              # CLI: init-assets, crop-photo, render-preview, audit
    └── silkscreen_kit.py              # Importable python-pptx + matplotlib halftone library
```

## Palettes

| Palette | Primary (~85%) | Secondary (~12%) | Accent (~3%) |
| :--- | :--- | :--- | :--- |
| `slate-teal` *(default)* | Deep Slate-Navy `#17364A` | Mineral Teal `#1B6B75` | Muted Terracotta `#C4622D` |
| `forest-ochre` | Deep Pine `#193A2E` | Sage Teal `#2B6D62` | Warm Ochre `#C27A2C` |
| `indigo-vermilion` | Prussian Indigo `#1C2B4B` | Steel Slate `#496580` | Muted Vermilion `#B84A39` |

## Install

Copy `skills/silkscreen-academic-pptx` into your agent's skills directory (for example `~/.agents/skills/`, `~/.codex/skills/`, or `~/.gemini/config/skills/`).
