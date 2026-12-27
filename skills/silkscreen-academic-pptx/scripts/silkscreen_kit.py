# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "python-pptx>=1.0.0",
#   "pillow>=10.0.0",
#   "matplotlib>=3.8.0",
#   "numpy>=1.24.0",
# ]
# ///
"""
Silkscreen Academic PPTX — Reusable Design & Engineering Library.

Provides:
  - 3 curated restrained 2-ink + 1-accent silkscreen palettes on warm paper
  - Native Office / WPS typography profiles (zh, en, bilingual)
  - Procedural silkscreen texture & 45°-staggered round-dot halftone generators
  - Zero-distortion photo cropping & optional 2-ink screenprint halftoning
  - Physical-inch isotropic 45° halftone helper for matplotlib diagrams
  - High-level python-pptx SilkscreenDeck builder with safe_save version bumping
"""
from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import re
from typing import Iterable, Sequence

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_LABEL_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt


def _hex_to_rgb(hex_code: str) -> tuple[int, int, int]:
    s = hex_code.lstrip("#")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))


def _hex_to_rgbcolor(hex_code: str) -> RGBColor:
    r, g, b = _hex_to_rgb(hex_code)
    return RGBColor(r, g, b)


@dataclass(frozen=True)
class PaletteSpec:
    name: str
    paper: str
    mat_offset: str
    white: str
    primary: str
    primary_dark: str
    secondary: str
    accent: str
    num_divider: str
    gold_soft: str
    slate: str
    slate_muted: str
    ice: str
    ice_sub: str
    divider_lead: str
    strip_bg: str
    strip_txt: str
    border: str
    row_alt: str
    hair_bottom: str

    def rgb(self, field_name: str) -> RGBColor:
        return _hex_to_rgbcolor(getattr(self, field_name))

    def tuple_rgb(self, field_name: str) -> tuple[int, int, int]:
        return _hex_to_rgb(getattr(self, field_name))


PALETTES: dict[str, PaletteSpec] = {
    "slate-teal": PaletteSpec(
        name="slate-teal",
        paper="#FBF6EE",
        mat_offset="#E9E3D9",
        white="#FFFFFF",
        primary="#17364A",
        primary_dark="#142F40",
        secondary="#1B6B75",
        accent="#C4622D",
        num_divider="#2B556B",
        gold_soft="#E8C267",
        slate="#52636D",
        slate_muted="#74848E",
        ice="#DDEBEF",
        ice_sub="#9EB7C4",
        divider_lead="#D8E7ED",
        strip_bg="#C7D2D7",
        strip_txt="#41525A",
        border="#D9E1E5",
        row_alt="#F3F6F7",
        hair_bottom="#DCE3E8",
    ),
    "forest-ochre": PaletteSpec(
        name="forest-ochre",
        paper="#FBF6EE",
        mat_offset="#EAE4DA",
        white="#FFFFFF",
        primary="#193A2E",
        primary_dark="#143026",
        secondary="#2B6D62",
        accent="#C27A2C",
        num_divider="#2D5849",
        gold_soft="#E6C978",
        slate="#51635C",
        slate_muted="#75867F",
        ice="#DFECE6",
        ice_sub="#A2BEB3",
        divider_lead="#D9E9E2",
        strip_bg="#C8D4CE",
        strip_txt="#3E524A",
        border="#D7E1DC",
        row_alt="#F2F6F4",
        hair_bottom="#DCE4E0",
    ),
    "indigo-vermilion": PaletteSpec(
        name="indigo-vermilion",
        paper="#FBF6EE",
        mat_offset="#EAE4DC",
        white="#FFFFFF",
        primary="#1C2B4B",
        primary_dark="#16223C",
        secondary="#496580",
        accent="#B84A39",
        num_divider="#344B73",
        gold_soft="#E8C776",
        slate="#555E6E",
        slate_muted="#788190",
        ice="#E1E7F1",
        ice_sub="#A3B0C6",
        divider_lead="#DCE3EE",
        strip_bg="#C9CFD9",
        strip_txt="#424B5B",
        border="#D9DFE7",
        row_alt="#F3F5F8",
        hair_bottom="#DDE2EA",
    ),
}


@dataclass(frozen=True)
class FontProfile:
    lang: str
    disp_ea: str
    disp_latin: str
    body_ea: str
    body_latin: str
    allowed_ea: frozenset[str]
    allowed_latin: frozenset[str]


FONT_PROFILES: dict[str, FontProfile] = {
    "zh": FontProfile(
        lang="zh",
        disp_ea="STZhongsong",
        disp_latin="Georgia",
        body_ea="DengXian",
        body_latin="Bahnschrift",
        allowed_ea=frozenset({"STZhongsong", "DengXian"}),
        allowed_latin=frozenset({"Georgia", "Bahnschrift"}),
    ),
    "bilingual": FontProfile(
        lang="bilingual",
        disp_ea="STZhongsong",
        disp_latin="Georgia",
        body_ea="DengXian",
        body_latin="Bahnschrift",
        allowed_ea=frozenset({"STZhongsong", "DengXian"}),
        allowed_latin=frozenset({"Georgia", "Bahnschrift"}),
    ),
    "en": FontProfile(
        lang="en",
        disp_ea="Georgia",
        disp_latin="Georgia",
        body_ea="Bahnschrift",
        body_latin="Bahnschrift",
        allowed_ea=frozenset({"Georgia", "Bahnschrift"}),
        allowed_latin=frozenset({"Georgia", "Bahnschrift"}),
    ),
}


# ---------------------------------------------------------------------------
# Procedural Silkscreen Textures & Photo Utilities
# ---------------------------------------------------------------------------

def _blend_rgb(c1: tuple[int, int, int], c2: tuple[int, int, int], alpha: float) -> tuple[int, int, int]:
    return tuple(int(round(a * (1.0 - alpha) + b * alpha)) for a, b in zip(c1, c2))


def make_paper_texture(dest: str | Path, paper_hex: str = "#FBF6EE", seed: int = 42) -> Path:
    """Synthesize a calm warm cotton paper texture (1600x900) with subtle fiber grain."""
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)
    base = np.array(_hex_to_rgb(paper_hex), dtype=np.float32)

    h, w = 900, 1600
    fine = rng.normal(0.0, 2.2, size=(h, w, 1)).astype(np.float32)
    coarse_small = rng.normal(0.0, 2.8, size=(h // 8, w // 8, 1)).astype(np.float32)
    coarse_img = Image.fromarray(
        np.clip(coarse_small[:, :, 0] * 12 + 128, 0, 255).astype(np.uint8), mode="L"
    ).resize((w, h), Image.Resampling.BICUBIC)
    coarse = ((np.asarray(coarse_img, dtype=np.float32) - 128.0) / 12.0)[:, :, None]

    # Subtle horizontal laid-paper fiber lines
    fiber = rng.normal(0.0, 0.7, size=(h, 1, 1)).astype(np.float32)
    img = np.clip(base[None, None, :] + fine + coarse * 0.75 + fiber, 0, 255).astype(np.uint8)
    Image.fromarray(img, mode="RGB").save(dest, quality=92)
    return dest


def make_halftone_tile(
    dest: str | Path,
    base_hex: str,
    dot_hex: str = "#FFFFFF",
    dot_alpha: float = 0.24,
    size: int = 960,
    step: int = 24,
    radius: float = 4.6,
) -> Path:
    """Generate a seamless 960x960 45-degree-staggered round-dot silkscreen tile."""
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    base_rgb = _hex_to_rgb(base_hex)
    dot_rgb = _blend_rgb(base_rgb, _hex_to_rgb(dot_hex), dot_alpha)

    # Render at 2x supersampling then downsample for crisp anti-aliased circles
    scale = 2
    s2 = size * scale
    step2 = step * scale
    r2 = radius * scale
    im = Image.new("RGB", (s2, s2), base_rgb)
    draw = ImageDraw.Draw(im)

    row = 0
    y = 0
    while y < s2 + step2:
        x_off = (step2 // 2) if (row % 2 == 1) else 0
        x = -step2 + x_off
        while x < s2 + step2:
            draw.ellipse((x - r2, y - r2, x + r2, y + r2), fill=dot_rgb)
            x += step2
        y += step2 // 2
        row += 1

    im_out = im.resize((size, size), Image.Resampling.LANCZOS)
    im_out.save(dest, quality=94)
    return dest


def generate_palette_assets(palette_name: str, assets_dir: str | Path) -> dict[str, str]:
    """Generate all procedural warm-paper & 45-degree halftone tiles for a palette."""
    if palette_name not in PALETTES:
        raise ValueError(f"Unknown palette '{palette_name}'. Choose from: {sorted(PALETTES)}")
    pal = PALETTES[palette_name]
    ad = Path(assets_dir)
    ad.mkdir(parents=True, exist_ok=True)

    outputs: dict[str, str] = {}
    outputs["paper_texture"] = str(make_paper_texture(ad / "paper_texture.jpg", pal.paper))
    outputs["tile_primary_dark"] = str(
        make_halftone_tile(
            ad / "tile_primary_dark.jpg",
            base_hex=pal.primary_dark,
            dot_hex=pal.ice,
            dot_alpha=0.22,
            size=960,
            step=10,
            radius=2.0,
        )
    )
    outputs["tile_primary"] = str(
        make_halftone_tile(
            ad / "tile_primary.jpg",
            base_hex=pal.primary,
            dot_hex="#FFFFFF",
            dot_alpha=0.28,
            size=960,
            step=10,
            radius=2.15,
        )
    )
    outputs["tile_secondary"] = str(
        make_halftone_tile(
            ad / "tile_secondary.jpg",
            base_hex=pal.secondary,
            dot_hex="#FFFFFF",
            dot_alpha=0.28,
            size=960,
            step=10,
            radius=2.15,
        )
    )
    outputs["tile_accent"] = str(
        make_halftone_tile(
            ad / "tile_accent.jpg",
            base_hex=pal.accent,
            dot_hex="#FFFFFF",
            dot_alpha=0.28,
            size=960,
            step=10,
            radius=2.15,
        )
    )
    outputs["tile_neutral"] = str(
        make_halftone_tile(
            ad / "tile_neutral.jpg",
            base_hex="#8B99A2",
            dot_hex="#FFFFFF",
            dot_alpha=0.30,
            size=960,
            step=10,
            radius=2.15,
        )
    )
    outputs["tile_linen_halftone"] = str(
        make_halftone_tile(
            ad / "tile_linen_halftone.jpg",
            base_hex="#F1ECE3",
            dot_hex="#C4B9A8",
            dot_alpha=0.72,
            size=960,
            step=10,
            radius=1.55,
        )
    )
    return outputs


def crop_and_optionally_halftone_photo(
    input_path: str | Path,
    dest_path: str | Path,
    width_in: float,
    height_in: float,
    bias: float = 0.5,
    halftone_palette: str | None = None,
    dot_pitch_px: int = 10,
) -> dict:
    """
    Crop a photo to the exact target aspect ratio (0.0% stretch) with directional bias
    (0.0 = keep left/top, 0.5 = center, 1.0 = keep right/bottom), and optionally convert
    to a two-ink 45-degree round-dot silkscreen print matching a curated palette.
    """
    if width_in <= 0 or height_in <= 0:
        raise ValueError("width_in and height_in must be positive.")
    bias = max(0.0, min(1.0, float(bias)))

    im = Image.open(input_path).convert("RGB")
    orig_w, orig_h = im.size
    target_ar = width_in / height_in
    orig_ar = orig_w / orig_h

    if orig_ar > target_ar:
        crop_h = orig_h
        crop_w = max(1, int(round(orig_h * target_ar)))
        x0 = int(round((orig_w - crop_w) * bias))
        y0 = 0
    else:
        crop_w = orig_w
        crop_h = max(1, int(round(orig_w / target_ar)))
        x0 = 0
        y0 = int(round((orig_h - crop_h) * bias))

    cropped = im.crop((x0, y0, x0 + crop_w, y0 + crop_h))

    if halftone_palette:
        if halftone_palette not in PALETTES:
            raise ValueError(f"Unknown halftone palette '{halftone_palette}'.")
        pal = PALETTES[halftone_palette]
        # Normalize resolution to ~1800px on long edge so dot density is crisp and consistent
        max_dim = 1800
        scale = min(1.0, max_dim / max(cropped.size))
        if scale < 1.0:
            cropped = cropped.resize(
                (max(1, int(round(cropped.width * scale))), max(1, int(round(cropped.height * scale)))),
                Image.Resampling.LANCZOS,
            )
        gray = np.asarray(cropped.convert("L").filter(ImageFilter.GaussianBlur(radius=0.6)), dtype=np.float32) / 255.0
        # Gentle contrast stretch for printmaking punch
        lo, hi = np.percentile(gray, [3, 97])
        if hi > lo + 1e-4:
            gray = np.clip((gray - lo) / (hi - lo), 0.0, 1.0)
        darkness = 1.0 - gray  # 0 = highlight, 1 = deep shadow

        h_px, w_px = darkness.shape
        yy, xx = np.mgrid[0:h_px, 0:w_px].astype(np.float32)
        # Rotate grid 45 degrees for authentic silkscreen halftone screen
        inv_sqrt2 = 0.70710678
        u = (xx + yy) * inv_sqrt2 / float(dot_pitch_px)
        v = (-xx + yy) * inv_sqrt2 / float(dot_pitch_px)
        du = (u - np.floor(u)) - 0.5
        dv = (v - np.floor(v)) - 0.5
        dist = np.sqrt(du * du + dv * dv)  # 0 at dot center, ~0.707 at cell corner

        # Map darkness to circle radius (calibrated so mid-tones show crisp round dots)
        dot_radius = np.sqrt(np.clip(darkness, 0.0, 1.0)) * 0.64
        ink_mask = np.clip((dot_radius - dist) * 14.0 + 0.5, 0.0, 1.0)

        # Two-ink blend: highlights = crisp ice-paper; mid-tones = secondary ink; shadows = primary ink
        c_paper = np.array(_blend_rgb(_hex_to_rgb(pal.paper), _hex_to_rgb(pal.ice), 0.35), dtype=np.float32)
        c_mid = np.array(_hex_to_rgb(pal.secondary), dtype=np.float32)
        c_dark = np.array(_hex_to_rgb(pal.primary_dark), dtype=np.float32)

        shadow_mix = np.clip((darkness - 0.42) / 0.42, 0.0, 1.0)[:, :, None]
        ink_color = c_mid[None, None, :] * (1.0 - shadow_mix) + c_dark[None, None, :] * shadow_mix
        out_arr = c_paper[None, None, :] * (1.0 - ink_mask[:, :, None]) + ink_color * ink_mask[:, :, None]
        cropped = Image.fromarray(np.clip(out_arr, 0, 255).astype(np.uint8), mode="RGB")

    dest = Path(dest_path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    cropped.save(dest, quality=94)
    return {
        "input": str(input_path),
        "output": str(dest),
        "original_size": [orig_w, orig_h],
        "cropped_size": [cropped.width, cropped.height],
        "target_aspect_ratio": round(target_ar, 5),
        "actual_aspect_ratio": round(cropped.width / cropped.height, 5),
        "halftone_palette": halftone_palette,
    }


# ---------------------------------------------------------------------------
# Matplotlib Physical-Inch Isotropic 45° Halftone Helper
# ---------------------------------------------------------------------------

def draw_halftone_rect(
    ax,
    x: float,
    y: float,
    w: float,
    h: float,
    facecolor: str,
    dot_color: str = "#FFFFFF",
    dot_alpha: float = 0.28,
    dot_pitch_in: float = 0.062,
    dot_size: float = 4.2,
    edgecolor: str = "none",
    lw: float = 0.0,
    ls: str = "-",
    zorder: float = 3,
):
    """
    Draw a matplotlib rectangle filled with genuine 45-degree-staggered round silkscreen
    halftone dots computed in physical inches (100% isotropic on any axis aspect ratio).
    """
    import matplotlib.patches as patches

    rect = patches.Rectangle(
        (x, y), w, h, facecolor=facecolor, edgecolor=edgecolor, lw=lw, ls=ls, zorder=zorder
    )
    ax.add_patch(rect)

    fig = ax.figure
    bbox = ax.get_position()
    ax_w_in = fig.get_figwidth() * bbox.width
    ax_h_in = fig.get_figheight() * bbox.height
    xlim = ax.get_xlim()
    ylim = ax.get_ylim()
    dx_data = dot_pitch_in * abs(xlim[1] - xlim[0]) / max(ax_w_in, 1e-6)
    dy_data = dot_pitch_in * abs(ylim[1] - ylim[0]) / max(ax_h_in, 1e-6)
    if dx_data <= 0 or dy_data <= 0:
        return rect

    xs: list[float] = []
    ys: list[float] = []
    row = 0
    yy = y + dy_data * 0.35
    while yy <= y + h - dy_data * 0.15:
        x_start = x + (dx_data * 0.5 if row % 2 else 0.0) + dx_data * 0.25
        xx = x_start
        while xx <= x + w - dx_data * 0.15:
            xs.append(xx)
            ys.append(yy)
            xx += dx_data
        yy += dy_data * 0.78
        row += 1

    if xs:
        sc = ax.scatter(
            xs, ys, s=dot_size, color=dot_color, alpha=dot_alpha, linewidths=0, zorder=zorder + 0.15
        )
        sc.set_clip_path(rect)
    return rect


# ---------------------------------------------------------------------------
# python-pptx SilkscreenDeck Builder
# ---------------------------------------------------------------------------

class SilkscreenDeck:
    """Restrained editorial + silkscreen python-pptx presentation builder."""

    def __init__(
        self,
        palette: str = "slate-teal",
        lang: str = "zh",
        assets_dir: str | Path = "assets",
        total_slides: int = 1,
    ):
        if palette not in PALETTES:
            raise ValueError(f"Unknown palette '{palette}'. Choose from: {sorted(PALETTES)}")
        if lang not in FONT_PROFILES:
            raise ValueError(f"Unknown lang '{lang}'. Choose from: {sorted(FONT_PROFILES)}")

        self.palette = PALETTES[palette]
        self.fonts = FONT_PROFILES[lang]
        self.assets_dir = Path(assets_dir)
        self.total_slides = total_slides
        self.warnings: list[str] = []

        self.prs = Presentation()
        self.prs.slide_width = Inches(13.333)
        self.prs.slide_height = Inches(7.500)
        self.blank_layout = self.prs.slide_layouts[6]

        # Auto-initialize palette textures if assets_dir doesn't contain them yet
        if not (self.assets_dir / "tile_primary.jpg").exists():
            generate_palette_assets(palette, self.assets_dir)

    def asset(self, filename: str) -> str:
        return str(self.assets_dir / filename)

    def new_slide(self):
        return self.prs.slides.add_slide(self.blank_layout)

    # --- Low-level XML typography & tiling ---

    def set_run_font(
        self,
        run,
        size_pt: float,
        bold: bool = False,
        color: RGBColor | None = None,
        display: bool = False,
    ):
        latin = self.fonts.disp_latin if display else self.fonts.body_latin
        ea = self.fonts.disp_ea if display else self.fonts.body_ea
        run.font.size = Pt(size_pt)
        run.font.bold = bold
        run.font.color.rgb = color if color is not None else self.palette.rgb("primary")
        run.font.name = latin
        rPr = run._r.get_or_add_rPr()
        for tag, face in (("a:latin", latin), ("a:ea", ea), ("a:cs", latin)):
            el = rPr.find(qn(tag))
            if el is None:
                el = OxmlElement(tag)
                rPr.append(el)
            el.set("typeface", face)

    @staticmethod
    def set_para_spacing(p, line_mult: float = 1.22, space_before_pt: float = 0, space_after_pt: float = 0):
        pPr = p._p.get_or_add_pPr()
        for btag in ("a:buChar", "a:buAutoNum"):
            old = pPr.find(qn(btag))
            if old is not None:
                pPr.remove(old)
        if pPr.find(qn("a:buNone")) is None:
            pPr.append(OxmlElement("a:buNone"))
        lnSpc = pPr.find(qn("a:lnSpc"))
        if lnSpc is not None:
            pPr.remove(lnSpc)
        lnSpc = OxmlElement("a:lnSpc")
        spcPct = OxmlElement("a:spcPct")
        spcPct.set("val", str(int(round(line_mult * 100000))))
        lnSpc.append(spcPct)
        pPr.append(lnSpc)
        if space_before_pt:
            p.space_before = Pt(space_before_pt)
        if space_after_pt:
            p.space_after = Pt(space_after_pt)

    @staticmethod
    def apply_tiled_blip_fill(target_container_xml, owner_part, img_path: str, sx: int = 100000, sy: int = 100000):
        _, rId = owner_part.get_or_add_image_part(img_path)
        for ftag in ("a:noFill", "a:solidFill", "a:gradFill", "a:blipFill", "a:pattFill", "a:grpFill"):
            old = target_container_xml.find(qn(ftag))
            if old is not None:
                target_container_xml.remove(old)
        blipFill = OxmlElement("a:blipFill")
        blip = OxmlElement("a:blip")
        blip.set(qn("r:embed"), rId)
        blipFill.append(blip)
        blipFill.append(OxmlElement("a:srcRect"))
        tile = OxmlElement("a:tile")
        tile.set("tx", "0")
        tile.set("ty", "0")
        tile.set("sx", str(sx))
        tile.set("sy", str(sy))
        tile.set("flip", "none")
        tile.set("algn", "tl")
        blipFill.append(tile)
        ln = target_container_xml.find(qn("a:ln"))
        if ln is not None:
            target_container_xml.insert(list(target_container_xml).index(ln), blipFill)
        else:
            target_container_xml.append(blipFill)

    @staticmethod
    def apply_chart_series_tile(ser_xml, chart_part, img_path: str, sx: int = 100000, sy: int = 100000):
        img_part = chart_part.package.get_or_add_image_part(img_path)
        rId = chart_part.relate_to(img_part, RT.IMAGE)
        spPr = ser_xml.find(qn("c:spPr"))
        if spPr is None:
            spPr = OxmlElement("c:spPr")
            inserted = False
            for after_tag in ("c:tx", "c:order", "c:idx"):
                ref = ser_xml.find(qn(after_tag))
                if ref is not None:
                    ser_xml.insert(list(ser_xml).index(ref) + 1, spPr)
                    inserted = True
                    break
            if not inserted:
                ser_xml.append(spPr)
        for ftag in ("a:noFill", "a:solidFill", "a:gradFill", "a:blipFill", "a:pattFill"):
            old = spPr.find(qn(ftag))
            if old is not None:
                spPr.remove(old)
        blipFill = OxmlElement("a:blipFill")
        blip = OxmlElement("a:blip")
        blip.set(qn("r:embed"), rId)
        blipFill.append(blip)
        blipFill.append(OxmlElement("a:srcRect"))
        tile = OxmlElement("a:tile")
        tile.set("tx", "0")
        tile.set("ty", "0")
        tile.set("sx", str(sx))
        tile.set("sy", str(sy))
        tile.set("flip", "none")
        tile.set("algn", "tl")
        blipFill.append(tile)
        spPr.insert(0, blipFill)
        ln = spPr.find(qn("a:ln"))
        if ln is not None:
            spPr.remove(ln)
        ln = OxmlElement("a:ln")
        ln.set("w", "0")
        ln.append(OxmlElement("a:noFill"))
        spPr.append(ln)

    def insert_chart_dpt(self, ser_xml, chart_part, pt_idx: int, img_path: str):
        dPt = OxmlElement("c:dPt")
        idx_el = OxmlElement("c:idx")
        idx_el.set("val", str(pt_idx))
        dPt.append(idx_el)
        self.apply_chart_series_tile(dPt, chart_part, img_path)
        for before_tag in ("c:dLbls", "c:cat", "c:val"):
            ref = ser_xml.find(qn(before_tag))
            if ref is not None:
                ser_xml.insert(list(ser_xml).index(ref), dPt)
                return
        ser_xml.append(dPt)

    @staticmethod
    def set_cell_borders(cell, hex_color: str = "D9E1E5", width_emu: int = 6191):
        clean_hex = hex_color.lstrip("#")
        tcPr = cell._tc.get_or_add_tcPr()
        for tag in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
            old = tcPr.find(qn(tag))
            if old is not None:
                tcPr.remove(old)
            ln = OxmlElement(tag)
            ln.set("w", str(width_emu))
            sf = OxmlElement("a:solidFill")
            clr = OxmlElement("a:srgbClr")
            clr.set("val", clean_hex)
            sf.append(clr)
            ln.append(sf)
            dash = OxmlElement("a:prstDash")
            dash.set("val", "solid")
            ln.append(dash)
            tcPr.append(ln)

    # --- High-level slide primitives ---

    def add_rect(
        self,
        slide,
        x: float,
        y: float,
        w: float,
        h: float,
        fill_rgb: RGBColor | None = None,
        line_rgb: RGBColor | None = None,
        line_pt: float = 0.75,
    ):
        shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        shp.shadow.inherit = False
        if fill_rgb is not None:
            shp.fill.solid()
            shp.fill.fore_color.rgb = fill_rgb
        else:
            shp.fill.background()
        if line_rgb is not None:
            shp.line.color.rgb = line_rgb
            shp.line.width = Pt(line_pt)
        else:
            shp.line.fill.background()
        return shp

    def add_textbox(
        self,
        slide,
        x: float,
        y: float,
        w: float,
        h: float,
        text: str = "",
        size: float = 18,
        bold: bool = False,
        color: RGBColor | None = None,
        align=PP_ALIGN.LEFT,
        anchor=MSO_ANCHOR.TOP,
        line_mult: float = 1.22,
        display: bool = False,
    ):
        tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = anchor
        tf.margin_left = Inches(0)
        tf.margin_right = Inches(0)
        tf.margin_top = Inches(0)
        tf.margin_bottom = Inches(0)
        if text:
            for idx, line in enumerate(text.split("\n")):
                p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
                p.alignment = align
                self.set_para_spacing(p, line_mult=line_mult)
                r = p.add_run()
                r.text = line
                self.set_run_font(r, size, bold=bold, color=color, display=display)
        return tb

    def add_rich_para(
        self,
        tf,
        segments: Sequence[tuple],
        align=PP_ALIGN.LEFT,
        line_mult: float = 1.24,
        space_before: float = 0,
        space_after: float = 0,
        first: bool = False,
    ):
        """Each segment: (text, size_pt, bold, color_rgb[, display_bool])."""
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        p.alignment = align
        self.set_para_spacing(p, line_mult=line_mult, space_before_pt=space_before, space_after_pt=space_after)
        for seg in segments:
            txt, sz, bld, col = seg[:4]
            disp = bool(seg[4]) if len(seg) > 4 else False
            r = p.add_run()
            r.text = txt
            self.set_run_font(r, sz, bold=bld, color=col, display=disp)
        return p

    def add_chrome(
        self,
        slide,
        slide_num: int,
        section_tag: str = "",
        left_logo: str | Path | None = None,
        left_logo_max_h: float = 0.52,
        left_label: str = "",
        right_meta_top: str = "",
        right_meta_sub: str = "",
        footer_left: str = "",
        is_divider: bool = False,
        is_paper_tex: bool = False,
        photo_credit: str | None = None,
        photo_context: str | None = None,
    ):
        pal = self.palette
        if is_paper_tex or is_divider:
            slide.shapes.add_picture(self.asset("paper_texture.jpg"), Inches(0), Inches(0), Inches(13.333), Inches(7.5))
        else:
            self.add_rect(slide, 0, 0, 13.333, 7.5, fill_rgb=pal.rgb("paper"))

        if is_divider:
            self.add_rect(slide, 0, 6.854, 13.333, 0.233, fill_rgb=pal.rgb("strip_bg"))

        hdr_h = 1.104 if is_divider else 0.875
        self.add_rect(slide, 0, 0, 13.333, hdr_h, fill_rgb=pal.rgb("primary"))
        self.add_rect(slide, 0, 7.087, 13.333, 0.413, fill_rgb=pal.rgb("primary"))

        # Optional left logo (gracefully omitted if None or missing)
        if left_logo is not None:
            lp = Path(left_logo)
            if lp.exists():
                im = Image.open(lp)
                ar = im.width / max(im.height, 1)
                lh = min(left_logo_max_h, 0.56)
                lw = min(lh * ar, 2.20)
                lh = lw / ar
                ly = (0.875 - lh) / 2.0
                slide.shapes.add_picture(str(lp), Inches(0.667), Inches(ly), Inches(lw), Inches(lh))
            else:
                self.warnings.append(f"Slide {slide_num}: left_logo not found ({lp}); omitted cleanly.")
        elif left_label:
            self.add_textbox(
                slide, 0.667, 0.28, 3.20, 0.32, text=left_label,
                size=11.0, bold=True, color=pal.rgb("ice"), align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE,
            )

        if section_tag:
            self.add_textbox(
                slide, 4.10, 0.30, 5.133, 0.28, text=section_tag,
                size=11.0, bold=True, color=pal.rgb("ice"), align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
            )

        if right_meta_top or right_meta_sub:
            self.add_rect(slide, 12.625, 0.205, 0.036, 0.465, fill_rgb=pal.rgb("secondary"))
            tb_r = self.add_textbox(slide, 9.20, 0.185, 3.31, 0.50, align=PP_ALIGN.RIGHT)
            first = True
            if right_meta_top:
                self.add_rich_para(
                    tb_r.text_frame, [(right_meta_top, 11.2, True, pal.rgb("ice"))],
                    align=PP_ALIGN.RIGHT, line_mult=1.08, first=first,
                )
                first = False
            if right_meta_sub:
                self.add_rich_para(
                    tb_r.text_frame, [(right_meta_sub, 9.0, False, pal.rgb("ice_sub"))],
                    align=PP_ALIGN.RIGHT, line_mult=1.08, space_before=0 if first else 2, first=first,
                )

        if footer_left:
            self.add_textbox(
                slide, 0.667, 7.185, 6.1, 0.22, text=footer_left,
                size=9.5, bold=False, color=pal.rgb("ice"), align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE,
            )

        if photo_context:
            self.add_textbox(
                slide, 6.875, 6.872, 5.8, 0.20, text=photo_context,
                size=8.8, bold=False, color=pal.rgb("strip_txt"), align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE,
            )
        if photo_credit:
            self.add_textbox(
                slide, 6.875, 7.185, 4.1, 0.22, text=photo_credit,
                size=9.0, bold=False, color=pal.rgb("ice"), align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE,
            )

        self.add_textbox(
            slide, 11.125, 7.175, 1.542, 0.24,
            text=f"{slide_num} / {self.total_slides}",
            size=11.5, bold=False, color=pal.rgb("ice"), align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE,
        )

    def add_title(self, slide, title_text: str, size: float = 29.5):
        self.add_rect(slide, 0.425, 1.055, 0.048, 0.41, fill_rgb=self.palette.rgb("secondary"))
        self.add_textbox(
            slide, 0.667, 0.945, 12.000, 0.64, text=title_text,
            size=size, bold=True, color=self.palette.rgb("primary"),
            align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, display=True,
        )

    def add_footnote(self, slide, text: str):
        self.add_textbox(
            slide, 0.667, 6.68, 12.00, 0.30, text=text,
            size=11.5, bold=False, color=self.palette.rgb("slate_muted"),
            align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE,
        )

    def add_gallery_framed_print(
        self,
        slide,
        x: float,
        y: float,
        w: float,
        h: float,
        img_path: str | Path,
        offset: float = 0.10,
        pad: float = 0.07,
    ):
        """Mount a certificate or key figure on a warm-linen halftone offset mat with 0.0% distortion."""
        pal = self.palette
        plate = self.add_rect(
            slide, x + offset, y + offset, w, h,
            fill_rgb=pal.rgb("mat_offset"), line_rgb=pal.rgb("border"), line_pt=0.45,
        )
        self.apply_tiled_blip_fill(plate._element.spPr, slide.part, self.asset("tile_linen_halftone.jpg"))
        self.add_rect(slide, x, y, w, h, fill_rgb=pal.rgb("white"), line_rgb=pal.rgb("strip_bg"), line_pt=0.85)

        ip = Path(img_path)
        if not ip.exists():
            self.warnings.append(f"Gallery print image missing: {ip}")
            return
        im = Image.open(ip)
        nat_ar = im.width / max(im.height, 1)
        max_w = max(0.2, w - 2.0 * pad)
        max_h = max(0.2, h - 2.0 * pad)
        if max_w / max_h > nat_ar:
            img_h = max_h
            img_w = img_h * nat_ar
        else:
            img_w = max_w
            img_h = img_w / nat_ar
        ix = x + (w - img_w) / 2.0
        iy = y + (h - img_h) / 2.0
        slide.shapes.add_picture(str(ip), Inches(ix), Inches(iy), Inches(img_w), Inches(img_h))

    def add_divider_slide(
        self,
        slide_num: int,
        eyebrow: str,
        big_title: str,
        lead_text: str,
        right_mode: str = "numeral",
        numeral: str = "01",
        side_caption: str = "",
        photo_path: str | Path | None = None,
        photo_context: str | None = None,
        photo_credit: str | None = None,
        **chrome_kwargs,
    ):
        pal = self.palette
        slide = self.new_slide()

        use_photo = False
        if right_mode == "photo" and photo_path is not None:
            if Path(photo_path).exists():
                use_photo = True
            else:
                self.warnings.append(
                    f"Slide {slide_num}: divider photo '{photo_path}' not found; fell back to numeral '{numeral}'."
                )

        self.add_chrome(
            slide,
            slide_num,
            is_divider=True,
            photo_context=photo_context if use_photo else None,
            photo_credit=photo_credit if use_photo else None,
            **chrome_kwargs,
        )

        plate = self.add_rect(slide, 0.0, 1.104, 6.667, 5.750, fill_rgb=pal.rgb("primary"))
        self.apply_tiled_blip_fill(plate._element.spPr, slide.part, self.asset("tile_primary_dark.jpg"))

        self.add_textbox(slide, 0.667, 1.82, 5.5, 0.40, text=eyebrow, size=14.5, bold=True, color=pal.rgb("gold_soft"))
        self.add_textbox(
            slide, 0.667, 2.50, 5.65, 1.88, text=big_title, size=43.0, bold=True,
            color=pal.rgb("white"), line_mult=1.20, display=True,
        )
        self.add_textbox(
            slide, 0.688, 4.70, 5.45, 1.00, text=lead_text, size=18.5, bold=False,
            color=pal.rgb("divider_lead"), line_mult=1.35,
        )

        self.add_rect(slide, 0.667, 5.993, 0.984, 0.020, fill_rgb=pal.rgb("secondary"))
        self.add_rect(slide, 0.667, 6.277, 0.612, 0.020, fill_rgb=pal.rgb("secondary"))
        self.add_rect(slide, 0.667, 6.561, 0.306, 0.020, fill_rgb=pal.rgb("secondary"))

        if use_photo:
            slide.shapes.add_picture(str(photo_path), Inches(6.667), Inches(1.104), Inches(6.666), Inches(5.750))
        else:
            self.add_textbox(
                slide, 7.20, 2.15, 5.60, 2.65, text=numeral,
                size=148.0, bold=True, color=pal.rgb("num_divider"),
                align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
            )
            self.add_rect(slide, 9.25, 4.96, 1.50, 0.016, fill_rgb=pal.rgb("border"))
            if side_caption:
                self.add_textbox(
                    slide, 7.20, 5.18, 5.60, 0.56, text=side_caption,
                    size=17.5, bold=False, color=pal.rgb("slate"), align=PP_ALIGN.CENTER, line_mult=1.30,
                )
        return slide

    def add_styled_table(
        self,
        slide,
        x: float,
        y: float,
        w: float,
        h: float,
        col_widths: Sequence[float],
        headers: Sequence[str],
        rows: Sequence[Sequence],
        font_pt: float = 14.0,
        hdr_pt: float = 14.5,
        hdr_h: float = 0.50,
        row_h: float = 0.72,
    ):
        pal = self.palette
        n_rows = 1 + len(rows)
        n_cols = len(headers)
        shape = slide.shapes.add_table(n_rows, n_cols, Inches(x), Inches(y), Inches(w), Inches(h))
        tbl = shape.table
        tbl._tbl.tblPr.set("firstRow", "0")
        tbl._tbl.tblPr.set("bandRow", "0")

        for j, cw in enumerate(col_widths):
            tbl.columns[j].width = Inches(cw)
        tbl.rows[0].height = Inches(hdr_h)
        for i in range(1, n_rows):
            tbl.rows[i].height = Inches(row_h)

        for j, htxt in enumerate(headers):
            cell = tbl.cell(0, j)
            cell.margin_left = Inches(0.14)
            cell.margin_right = Inches(0.12)
            cell.margin_top = Inches(0.06)
            cell.margin_bottom = Inches(0.06)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            self.set_cell_borders(cell, pal.border, 6191)
            self.apply_tiled_blip_fill(cell._tc.get_or_add_tcPr(), slide.part, self.asset("tile_primary.jpg"))
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT
            self.set_para_spacing(p, line_mult=1.12)
            r = p.add_run()
            r.text = htxt
            self.set_run_font(r, hdr_pt, bold=True, color=pal.rgb("white"))

        for i, row_vals in enumerate(rows):
            row_bg = pal.rgb("white") if i % 2 == 0 else pal.rgb("row_alt")
            for j, val in enumerate(row_vals):
                cell = tbl.cell(i + 1, j)
                cell.margin_left = Inches(0.14)
                cell.margin_right = Inches(0.12)
                cell.margin_top = Inches(0.08)
                cell.margin_bottom = Inches(0.08)
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                self.set_cell_borders(cell, pal.border, 6191)
                cell.fill.solid()
                cell.fill.fore_color.rgb = row_bg
                tf = cell.text_frame
                tf.word_wrap = True
                if isinstance(val, list):
                    self.add_rich_para(tf, val, align=PP_ALIGN.LEFT, line_mult=1.22, first=True)
                else:
                    p = tf.paragraphs[0]
                    p.alignment = PP_ALIGN.LEFT
                    self.set_para_spacing(p, line_mult=1.22)
                    r = p.add_run()
                    r.text = str(val)
                    self.set_run_font(r, font_pt, bold=(j == 0), color=pal.rgb("primary"))
        return shape

    # --- Native PPTX chart helpers ---

    def style_chart_axis(self, axis, font_pt: float = 11.0, color: RGBColor | None = None,
                         has_grid: bool = False, line_color: str = "C2CDD3"):
        col = color if color is not None else self.palette.rgb("slate")
        axis.tick_labels.font.size = Pt(font_pt)
        axis.tick_labels.font.color.rgb = col
        axis.tick_labels.font.name = self.fonts.body_latin
        axis.has_major_gridlines = has_grid
        if has_grid:
            gl = axis.major_gridlines.format.line
            gl.color.rgb = RGBColor(0xE6, 0xEC, 0xEF)
            gl.width = Pt(0.6)
        axis.format.line.color.rgb = RGBColor.from_string(line_color)
        axis.format.line.width = Pt(0.8)

        ax_el = axis._element
        txPr = ax_el.find(qn("c:txPr"))
        if txPr is None:
            txPr = OxmlElement("c:txPr")
            txPr.append(OxmlElement("a:bodyPr"))
            txPr.append(OxmlElement("a:lstStyle"))
            p = OxmlElement("a:p")
            pPr = OxmlElement("a:pPr")
            defRPr = OxmlElement("a:defRPr")
            defRPr.set("sz", str(int(font_pt * 100)))
            sf = OxmlElement("a:solidFill")
            clr = OxmlElement("a:srgbClr")
            clr.set("val", f"{col[0]:02X}{col[1]:02X}{col[2]:02X}")
            sf.append(clr)
            defRPr.append(sf)
            for tag, face in (("a:latin", self.fonts.body_latin), ("a:ea", self.fonts.body_ea)):
                f_el = OxmlElement(tag)
                f_el.set("typeface", face)
                defRPr.append(f_el)
            pPr.append(defRPr)
            p.append(pPr)
            txPr.append(p)
            ax_el.append(txPr)
        else:
            for defRPr in txPr.findall(".//" + qn("a:defRPr")):
                ea = defRPr.find(qn("a:ea"))
                if ea is None:
                    ea = OxmlElement("a:ea")
                    defRPr.append(ea)
                ea.set("typeface", self.fonts.body_ea)

    @staticmethod
    def clear_chart_backgrounds(chart):
        cs = chart._chartSpace
        for target in (cs, cs.find(qn("c:chart")).find(qn("c:plotArea"))):
            spPr = target.find(qn("c:spPr"))
            if spPr is None:
                spPr = OxmlElement("c:spPr")
                target.append(spPr)
            for tag in ("a:solidFill", "a:gradFill", "a:blipFill", "a:noFill"):
                old = spPr.find(qn(tag))
                if old is not None:
                    spPr.remove(old)
            spPr.insert(0, OxmlElement("a:noFill"))
            ln = spPr.find(qn("a:ln"))
            if ln is not None:
                spPr.remove(ln)
            ln = OxmlElement("a:ln")
            ln.append(OxmlElement("a:noFill"))
            spPr.append(ln)

    def style_series_datalabels(
        self,
        series,
        font_pt: float = 11.5,
        color: RGBColor | None = None,
        fmt: str = "0",
        pos=XL_LABEL_POSITION.OUTSIDE_END,
    ):
        series.has_data_labels = True
        dl = series.data_labels
        dl.show_value = True
        dl.position = pos
        dl.number_format = fmt
        dl.number_format_is_linked = False
        dl.font.size = Pt(font_pt)
        dl.font.bold = True
        dl.font.color.rgb = color if color is not None else self.palette.rgb("primary")
        dl.font.name = self.fonts.body_latin

    # --- Graceful Save (auto version-bump if locked by WPS/PowerPoint) ---

    def safe_save(self, target_path: str | Path) -> tuple[Path, bool, list[str]]:
        """
        Save presentation to target_path. If target_path is locked (PermissionError),
        automatically increment _v2 / _v3 / ... and record a notice in warnings.
        """
        path = Path(target_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            self.prs.save(str(path))
            return path, False, list(self.warnings)
        except PermissionError:
            stem = path.stem
            m = re.search(r"_v(\d+)$", stem)
            if m:
                base = stem[: m.start()]
                ver = int(m.group(1)) + 1
            else:
                base = stem
                ver = 2
            while ver < 100:
                alt = path.with_name(f"{base}_v{ver}{path.suffix}")
                try:
                    self.prs.save(str(alt))
                    self.warnings.append(
                        f"Target file '{path.name}' was locked; saved cleanly as '{alt.name}' instead."
                    )
                    return alt, True, list(self.warnings)
                except PermissionError:
                    ver += 1
            raise
