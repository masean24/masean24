#!/usr/bin/env python3
"""Shared SVG typography, palette, RDR monogram, and 8x8 Ordered Bayer Alpine
renderer for the masean24 GitHub profile — matching https://raihandaris.web.id.
"""

import math
import os
import re
import tempfile
import urllib.request

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(REPO_ROOT, "assets")
FONT_CACHE_DIR = os.environ.get(
    "FONT_CACHE_DIR", os.path.join(tempfile.gettempdir(), "masean24-fonts")
)

FONT_URLS = {
    "PlusJakartaSans-VF.ttf": "https://raw.githubusercontent.com/google/fonts/main/ofl/plusjakartasans/PlusJakartaSans%5Bwght%5D.ttf",
    "JetBrainsMono-VF.ttf": "https://raw.githubusercontent.com/google/fonts/main/ofl/jetbrainsmono/JetBrainsMono%5Bwght%5D.ttf",
}

# Exact 8x8 Ordered Bayer Threshold Matrix normalized to (0, 1) — matches BayerAlpineCanvas.tsx
BAYER8 = [
    (v + 0.5) / 64.0
    for v in [
        0, 32, 8, 40, 2, 34, 10, 42,
        48, 16, 56, 24, 50, 18, 58, 26,
        12, 44, 4, 36, 14, 46, 6, 38,
        60, 28, 52, 20, 62, 30, 54, 22,
        3, 35, 11, 43, 1, 33, 9, 41,
        51, 19, 59, 27, 49, 17, 57, 25,
        15, 47, 7, 39, 13, 45, 5, 37,
        63, 31, 55, 23, 61, 29, 53, 21,
    ]
]


def palette(dark: bool) -> dict:
    if dark:
        return {
            "bg": "#0E0E0D",
            "surface": "#161614",
            "tab": "#1A1917",
            "stone": "#21201D",
            "border": "#292825",
            "border_strong": "#3B3934",
            "ink": "#F4F3EE",
            "ink_inv": "#0E0E0D",
            "muted": "#9B9890",
            "accent": "#E67A59",
            "bayer_fg": "#F4F3EE",
            "bayer_accent": "#E67A59",
            "lang_ramp": ["#F4F3EE", "#E67A59", "#9B9890", "#5C5A55", "#363430"],
            "pill_primary_bg": "#F4F3EE",
            "pill_primary_fg": "#0E0E0D",
            "pill_primary_sub": "#5C5A55",
        }
    return {
        "bg": "#F6F5F0",
        "surface": "#FCFCFA",
        "tab": "#F1EFE9",
        "stone": "#ECEAE3",
        "border": "#DFDDD4",
        "border_strong": "#C8C4B8",
        "ink": "#141413",
        "ink_inv": "#FCFCFA",
        "muted": "#5C5A55",
        "accent": "#C95232",
        "bayer_fg": "#141413",
        "bayer_accent": "#C95232",
        "lang_ramp": ["#141413", "#C95232", "#5C5A55", "#9B9890", "#CCC8BC"],
        "pill_primary_bg": "#141413",
        "pill_primary_fg": "#FCFCFA",
        "pill_primary_sub": "#C8C4B8",
    }


def int_path(d: str) -> str:
    return re.sub(r"-?\d+\.\d+", lambda m: str(int(round(float(m.group(0))))), d)


class VectorFont:
    def __init__(self, key: str, ttfont: TTFont):
        self.key = key
        self.upem = ttfont["head"].unitsPerEm
        self.cmap = ttfont.getBestCmap()
        self.glyph_set = ttfont.getGlyphSet()
        self.hmtx = ttfont["hmtx"].metrics
        self.kern = {}
        if "kern" in ttfont:
            for sub in ttfont["kern"].kernTables:
                if getattr(sub, "format", None) == 0:
                    for (g1, g2), val in sub.kernTable.items():
                        self.kern[(g1, g2)] = val
        self._raw = {}

    def raw_glyph(self, gname: str) -> str:
        if gname not in self._raw:
            pen = SVGPathPen(self.glyph_set)
            if gname in self.glyph_set:
                self.glyph_set[gname].draw(pen)
            self._raw[gname] = int_path(pen.getCommands())
        return self._raw[gname]

    def measure(self, text: str, size: float, ls: float = 0.0) -> float:
        scale = size / self.upem
        x = 0.0
        prev = None
        for ch in text:
            gn = self.cmap.get(ord(ch)) or self.cmap.get(ord(" "))
            if prev and (prev, gn) in self.kern:
                x += self.kern[(prev, gn)] * scale
            adv, _ = self.hmtx.get(gn, (self.upem * 0.5, 0))
            x += adv * scale + ls
            prev = gn
        return x - ls if text else 0.0


class SvgCanvas:
    def __init__(self, prefix: str):
        self.prefix = prefix
        self.glyphs = {}
        self.defs = []
        self.body = []

    def _gid(self, vf: VectorFont, gn: str):
        key = (vf.key, gn)
        if key not in self.glyphs:
            d = vf.raw_glyph(gn)
            if not d:
                self.glyphs[key] = None
                return None
            gid = f"{self.prefix}g{len(self.defs)}"
            self.glyphs[key] = gid
            self.defs.append(f'<path id="{gid}" d="{d}"/>')
        return self.glyphs[key]

    def raw(self, s: str):
        self.body.append(s)

    def text(
        self,
        vf: VectorFont,
        txt: str,
        x: float,
        y: float,
        size: float,
        fill: str,
        ls: float = 0.0,
        anchor: str = "start",
    ) -> float:
        scale = size / vf.upem
        tw = vf.measure(txt, size, ls)
        cur = x - tw / 2.0 if anchor == "middle" else (x - tw if anchor == "end" else x)
        uses = []
        prev = None
        for ch in txt:
            gn = vf.cmap.get(ord(ch)) or self.cmap.get(ord(" "))
            if prev and (prev, gn) in vf.kern:
                cur += vf.kern[(prev, gn)] * scale
            gid = self._gid(vf, gn)
            if gid:
                uses.append(f'<use href="#{gid}" x="{int(round(cur / scale))}"/>')
            adv, _ = vf.hmtx.get(gn, (vf.upem * 0.5, 0))
            cur += adv * scale + ls
            prev = gn
        if uses:
            s = f"{scale:.5f}".rstrip("0").rstrip(".")
            self.body.append(
                f'<g transform="translate(0,{y:.1f}) scale({s},-{s})" fill="{fill}">'
                + "".join(uses)
                + "</g>"
            )
        return tw


def ensure_fonts() -> dict:
    os.makedirs(FONT_CACHE_DIR, exist_ok=True)
    for fname, url in FONT_URLS.items():
        path = os.path.join(FONT_CACHE_DIR, fname)
        if not os.path.exists(path):
            urllib.request.urlretrieve(url, path)

    def inst(key: str, fn: str, wght: int) -> VectorFont:
        f = TTFont(os.path.join(FONT_CACHE_DIR, fn))
        f = instantiateVariableFont(f, {"wght": wght}, inplace=True)
        return VectorFont(key, f)

    return {
        "sans_r": inst("sr", "PlusJakartaSans-VF.ttf", 400),
        "sans_m": inst("sm", "PlusJakartaSans-VF.ttf", 500),
        "sans_sb": inst("ss", "PlusJakartaSans-VF.ttf", 600),
        "sans_b": inst("sb", "PlusJakartaSans-VF.ttf", 700),
        "mono_r": inst("mr", "JetBrainsMono-VF.ttf", 400),
        "mono_m": inst("mm", "JetBrainsMono-VF.ttf", 500),
    }


def rdr_monogram(x: float, y: float, height: float, fill: str) -> str:
    """Official RDR 3-part geometric monogram (clean zero-spike path 2)."""
    s = height / 208.0
    return (
        f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.4f})" fill="{fill}">'
        '<path d="M54 0H221A67.5 67.5 0 0 1 224 134L174 100H215A28.5 28.5 0 0 0 215 43H103Q92 43 85 34L54 0Z"/>'
        '<path d="M0 162H53L130 80Q138 74 152 74H100Q82 74 70 86L0 162Z"/>'
        '<path d="M150 100L270 206H205L118 128L150 100Z"/>'
        "</g>"
    )


def arrow_ne(x: float, y: float, color: str, sz: float = 10.5, sw: float = 1.55) -> str:
    return (
        f'<path d="M{x:.1f} {y + sz:.1f}L{x + sz:.1f} {y:.1f}'
        f'M{x + sz * 0.28:.1f} {y:.1f}H{x + sz:.1f}V{y + sz * 0.72:.1f}" '
        f'stroke="{color}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"/>'
    )


def _hash1(n: float) -> float:
    s = math.sin(n * 127.1 + 311.7) * 43758.5453123
    return s - math.floor(s)


def _noise1d(x: float) -> float:
    i = math.floor(x)
    f = x - i
    u = f * f * (3.0 - 2.0 * f)
    return _hash1(i) * (1.0 - u) + _hash1(i + 1.0) * u


def _ridged_mountain(x: float, seed: float, octaves: int = 5) -> float:
    total = 0.0
    amp = 0.54
    freq = 1.0
    weight = 1.0
    for o in range(octaves):
        n = _noise1d(x * freq + seed * 17.3 + o * 31.7)
        n = 1.0 - abs(n * 2.0 - 1.0)
        n = n * n * weight
        weight = min(1.0, max(0.25, n * 1.6))
        total += n * amp
        freq *= 2.12
        amp *= 0.5
    return total


def bayer_alpine_svg(
    x0: float,
    y0: float,
    width_px: int,
    height_px: int,
    variant: str,
    fg_color: str,
    accent_color: str,
    dot: int = 2,
    feather_bottom: bool = False,
) -> str:
    """Renders crisp run-length-encoded 2px 8x8 Ordered Bayer Alpine mountain ridges
    using the exact ridged fBm + decay formula from BayerAlpineCanvas.tsx.
    """
    is_hero = variant == "hero"
    w = width_px // dot
    h = height_px // dot
    num_layers = 5 if is_hero else 6
    crest = [0.42, 0.54, 0.66, 0.78, 0.90] if is_hero else [0.54, 0.66, 0.76, 0.85, 0.93, 0.99]
    base_fade = [0.06, 0.11, 0.18, 0.30, 0.62] if is_hero else [0.10, 0.16, 0.22, 0.34, 0.52, 0.94]
    decay = [5.6, 5.1, 4.5, 3.6, 2.0] if is_hero else [5.2, 4.8, 4.4, 3.8, 2.9, 1.0]
    seed_base = 11.4 if is_hero else 3.1
    t = 1.4

    ridges = []
    for l in range(num_layers):
        speed = (0.01 + l * 0.006) if is_hero else (0.014 + l * 0.008)
        scale = (2.4 + l * 0.8) if is_hero else (2.6 + l * 0.85)
        # Offset Hero/Footer ridge base slightly lower so tallest crests breathe cleanly inside the sky
        base_h = (0.24 + l * 0.155) if is_hero else (0.17 + l * 0.142)
        amp = (0.34 - l * 0.022) if is_hero else (0.35 - l * 0.025)
        shift = t * speed
        row = []
        for x in range(w):
            nx = (x / w) * scale + shift
            peak = _ridged_mountain(nx, seed_base + l * 5.7, 5)
            row.append(base_h + (0.62 - peak) * amp)
        ridges.append(row)

    feather_start = 0.86 if feather_bottom else 1.01
    fg_cmds = []
    ac_cmds = []

    for y in range(h):
        ny = y / h
        bayer_row = (y & 7) << 3
        edge_fade = (
            max(0.0, 1.0 - (ny - feather_start) / max(0.05, 1.0 - feather_start))
            if feather_bottom and ny > feather_start
            else 1.0
        )

        # Run-length encode horizontal spans for compact crisp SVG paths
        run_fg_start = -1
        for x in range(w):
            density = 0.0
            is_crest_accent = False
            for l in range(num_layers - 1, -1, -1):
                ry = ridges[l][x]
                if ny >= ry:
                    depth = ny - ry
                    density = base_fade[l] + (crest[l] - base_fade[l]) * math.exp(-depth * decay[l])
                    if depth < 0.028:
                        density = min(0.99, density + (0.11 if is_hero else 0.13))
                        if l == num_layers - 2 and depth < 0.024:
                            is_crest_accent = True
                    break
            density *= edge_fade
            thresh = BAYER8[bayer_row | (x & 7)]
            if density > thresh:
                # Restrained warm accent shimmer only on a sparse slice of one ridge crest
                if (
                    is_crest_accent
                    and (0.28 < (x / w) < 0.42 or 0.68 < (x / w) < 0.81)
                    and BAYER8[((y + 3) & 7) << 3 | ((x + 5) & 7)] < 0.46
                ):
                    if run_fg_start >= 0:
                        px = x0 + run_fg_start * dot
                        py = y0 + y * dot
                        pw = (x - run_fg_start) * dot
                        fg_cmds.append(f"M{int(px)} {int(py)}h{int(pw)}v{dot}h-{int(pw)}z")
                        run_fg_start = -1
                    ax = int(x0 + x * dot)
                    ay = int(y0 + y * dot)
                    ac_cmds.append(f"M{ax} {ay}h{dot}v{dot}h-{dot}z")
                else:
                    if run_fg_start < 0:
                        run_fg_start = x
            else:
                if run_fg_start >= 0:
                    px = x0 + run_fg_start * dot
                    py = y0 + y * dot
                    pw = (x - run_fg_start) * dot
                    fg_cmds.append(f"M{int(px)} {int(py)}h{int(pw)}v{dot}h-{int(pw)}z")
                    run_fg_start = -1
        if run_fg_start >= 0:
            px = x0 + run_fg_start * dot
            py = y0 + y * dot
            pw = (w - run_fg_start) * dot
            fg_cmds.append(f"M{int(px)} {int(py)}h{int(pw)}v{dot}h-{int(pw)}z")

    parts = []
    if fg_cmds:
        parts.append(f'<path d="{"".join(fg_cmds)}" fill="{fg_color}" shape-rendering="crispEdges"/>')
    if ac_cmds:
        parts.append(
            f'<path d="{"".join(ac_cmds)}" fill="{accent_color}" shape-rendering="crispEdges"/>'
        )
    return "".join(parts)
