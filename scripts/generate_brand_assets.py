#!/usr/bin/env python3
"""Generates all static Swiss editorial SVGs for the masean24 GitHub profile
(Hero, Nav Pills, Section Headers, 5 Project Binder Cards, 4-Layer Stack Blueprint,
and Footer with 6-layer Ordered Bayer Alpine ridges).
"""

import os
from svg_kit import (
    ASSETS_DIR,
    SvgCanvas,
    arrow_ne,
    bayer_alpine_svg,
    ensure_fonts,
    palette,
    rdr_monogram,
)

PROJECTS = [
    {
        "slug": "lenterabumi",
        "code": "01",
        "title": "Lentera Bumi",
        "badge": "Rank #14 / 109",
        "badge_accent": True,
        "year": "2026",
        "desc": "Geohazard proxy, dual-driver cache & Web Push API for PVMBG.",
        "m1_label": "Security & Reliability",
        "m1_value": "15 Controls · 0 Vulns",
        "m2_label": "Contract & Tests",
        "m2_value": "21 Schemas · 45 Tests",
        "stack": "TypeScript · Fastify · PostgreSQL · SQLite · Docker",
    },
    {
        "slug": "kodie",
        "code": "02",
        "title": "Kodie",
        "badge": "Rank #17 / 93",
        "badge_accent": True,
        "year": "2026",
        "desc": "K-12 coding academy RLS schema, RPCs & Hybrid RAG mentor.",
        "m1_label": "Database & Compliance",
        "m1_value": "27 Tables · 100% RLS",
        "m2_label": "Transactional Backend",
        "m2_value": "29 RPCs · 3 Edge Fns",
        "stack": "TypeScript · Supabase · PostgreSQL · pgvector · Next.js",
    },
    {
        "slug": "nusamatra",
        "code": "03",
        "title": "Nusa Matra",
        "badge": "WIA · UPN",
        "badge_accent": False,
        "year": "2026",
        "desc": "Unified FastAPI Data Hub harmonizing 6 national agency datasets.",
        "m1_label": "National Coverage",
        "m1_value": "514 Regencies · 38 Prov",
        "m2_label": "Test Verification",
        "m2_value": "199 / 199 Pytest",
        "stack": "Python · FastAPI · Pydantic v2 · SQLite · GeoJSON",
    },
    {
        "slug": "satunama",
        "code": "04",
        "title": "Satu Nama",
        "badge": "In Dev",
        "badge_accent": False,
        "in_dev": True,
        "year": "2026",
        "desc": "Civic document name-alignment advisor & zero-PII reporting API.",
        "m1_label": "Contract-Tested API",
        "m1_value": "6 Endpoints · OpenAPI 3",
        "m2_label": "Reporter Privacy",
        "m2_value": "Zero IP / UA / Text",
        "stack": "TypeScript · Hono · PostgreSQL · Drizzle · Vitest",
    },
    {
        "slug": "eduearth",
        "code": "05",
        "title": "EduEarth",
        "badge": "Solo Build",
        "badge_accent": False,
        "year": "2026",
        "desc": "Flutter & PostGIS mobile app mapping verified renewable plants.",
        "m1_label": "Verified Plants",
        "m1_value": "128 On-Grid (>= 1 MW)",
        "m2_label": "Spatial Backend",
        "m2_value": "23 SQL + PostGIS RPCs",
        "stack": "Flutter · Dart · Riverpod · Supabase · PostGIS",
    },
]

STACK_LAYERS = [
    ("01", "Languages & Core", ["TypeScript", "Python", "Go", "SQL", "Dart"]),
    ("02", "Interface & Web", ["React 19", "Next.js", "Tailwind CSS", "Flutter", "Vite"]),
    ("03", "APIs & Persistence", ["Fastify · Hono", "FastAPI", "PostgreSQL", "Supabase · RLS", "Drizzle ORM"]),
    ("04", "AI, Data & Infra", ["pgvector · RAG", "PostGIS", "Docker · Linux", "Vitest · Pytest", "Git · Actions"]),
]


def render_hero(F: dict, dark: bool) -> str:
    c = palette(dark)
    s = "hD" if dark else "hL"
    w, h = 880, 356
    cv = SvgCanvas(s)

    # Top editorial masthead bar
    cv.raw(rdr_monogram(32, 24, 18, c["ink"]))
    cv.text(F["sans_sb"], "Raihan Daris", 66, 38.5, 14.5, c["ink"], ls=-0.25)

    # Live availability readout (top right)
    avail_txt = "SWE Intern · Feb 2027 · Hybrid (JKT/TNG) or Remote"
    av_w = F["sans_m"].measure(avail_txt, 11.5, -0.05)
    dot_x = w - 32 - av_w - 13
    cv.raw(
        f'<circle cx="{dot_x:.1f}" cy="34" r="3.4" fill="{c["accent"]}"/>'
        f'<circle cx="{dot_x:.1f}" cy="34" r="6.8" fill="{c["accent"]}" fill-opacity="0.22" class="pulse"/>'
    )
    cv.text(F["sans_m"], avail_txt, w - 32, 38.0, 11.5, c["muted"], ls=-0.05, anchor="end")

    cv.raw(f'<line x1="32" y1="58" x2="{w - 32}" y2="58" stroke="{c["border"]}" stroke-width="1"/>')

    # Primary monumental Neo-Grotesk headline (matches web hero 1:1)
    cv.text(F["sans_sb"], "Full-stack software, engineered", 32, 108, 37, c["ink"], ls=-1.35)
    cv.text(F["sans_sb"], "from schema to interface.", 32, 150, 37, c["ink"], ls=-1.35)

    # Supporting bio
    cv.text(
        F["sans_r"],
        "Informatics student at ITPLN (GPA 3.76) crafting resilient APIs, PostgreSQL systems, security,",
        32,
        180,
        13.5,
        c["muted"],
        ls=-0.1,
    )
    cv.text(
        F["sans_r"],
        "and applied AI — paired with calm, functional web and mobile interfaces.",
        32,
        199,
        13.5,
        c["muted"],
        ls=-0.1,
    )

    # 4-Column Discipline Strip
    cv.raw(f'<line x1="32" y1="216" x2="{w - 32}" y2="216" stroke="{c["border"]}" stroke-width="1"/>')
    cols = [
        ("Focus", "Backend & Full-Stack SWE"),
        ("Systems", "TypeScript, Python, PG, AI"),
        ("Education", "ITPLN · 2024–Present"),
        ("Practice", "Build. Learn. Explore."),
    ]
    col_x = [32, 260, 488, 690]
    for (lbl, val), cx in zip(cols, col_x):
        cv.text(F["sans_r"], lbl, cx, 234, 10.5, c["muted"])
        cv.text(F["sans_m"], val, cx, 250, 12.2, c["ink"], ls=-0.15)

    # Signature 5-layer 2px 8x8 Ordered Bayer Alpine Horizon at bottom
    horizon = bayer_alpine_svg(
        0,
        258,
        w,
        98,
        variant="hero",
        fg_color=c["bayer_fg"],
        accent_color=c["bayer_accent"],
        dot=2,
        feather_bottom=False,
    )

    return f'''<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <clipPath id="{s}cl"><rect width="{w}" height="{h}" rx="18"/></clipPath>
    {"".join(cv.defs)}
  </defs>
  <style>.pulse{{animation:rdrp 2.4s ease-in-out infinite;transform-origin:{dot_x:.1f}px 34px}}@keyframes rdrp{{0%,100%{{opacity:.38;transform:scale(.9)}}50%{{opacity:.08;transform:scale(1.38)}}}}</style>
  <g clip-path="url(#{s}cl)">
    <rect width="{w}" height="{h}" fill="{c["bg"]}"/>
    {horizon}
    {"".join(cv.body)}
  </g>
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="17.5" stroke="{c["border"]}"/>
</svg>'''


def render_pill(F: dict, dark: bool, key: str, title: str, sub: str, primary: bool = False) -> str:
    c = palette(dark)
    s = f"p{key}{'D' if dark else 'L'}"
    w, h = 210, 50
    cv = SvgCanvas(s)
    bg = c["pill_primary_bg"] if primary else c["surface"]
    bd = c["pill_primary_bg"] if primary else c["border"]
    fg = c["pill_primary_fg"] if primary else c["ink"]
    sub_c = c["pill_primary_sub"] if primary else c["muted"]
    arr_c = c["accent"] if not primary else c["pill_primary_fg"]

    cv.text(F["sans_sb"], title, 18, 22.5, 13.0, fg, ls=-0.2)
    cv.text(F["mono_r"], sub, 18, 37.5, 9.8, sub_c, ls=-0.1)
    cv.raw(arrow_ne(w - 27, 19.5, arr_c, 9.5, 1.5))

    return f'''<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>{"".join(cv.defs)}</defs>
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="13.5" fill="{bg}" stroke="{bd}"/>
  {"".join(cv.body)}
</svg>'''


def render_section_header(F: dict, dark: bool, key: str, title: str, meta: str) -> str:
    c = palette(dark)
    s = f"sec{key}{'D' if dark else 'L'}"
    w, h = 880, 52
    cv = SvgCanvas(s)
    cv.raw(f'<line x1="0" y1="12" x2="{w}" y2="12" stroke="{c["border"]}" stroke-width="1"/>')
    cv.text(F["sans_sb"], title, 0, 42, 20.5, c["ink"], ls=-0.6)
    cv.text(F["sans_r"], meta, w, 41, 11.8, c["muted"], ls=-0.05, anchor="end")
    return f'''<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>{"".join(cv.defs)}</defs>
  {"".join(cv.body)}
</svg>'''


def render_project_card(F: dict, dark: bool, p: dict) -> str:
    c = palette(dark)
    s = f"pc{p['code']}{'D' if dark else 'L'}"
    w, h = 432, 156
    cv = SvgCanvas(s)

    # Top 38px Archive Tab Header (mirrors StackingProjectBinder.tsx)
    cv.raw(f'<rect width="{w}" height="38" fill="{c["tab"]}"/>')
    cv.raw(f'<line x1="0" y1="38" x2="{w}" y2="38" stroke="{c["border"]}" stroke-width="1"/>')

    code_w = cv.text(F["sans_sb"], p["code"], 18, 23.5, 11.5, c["accent"], ls=0.1)
    title_x = 18 + code_w + 10
    title_w = cv.text(F["sans_sb"], p["title"], title_x, 23.5, 13.0, c["ink"], ls=-0.2)

    if p.get("in_dev"):
        px = title_x + title_w + 9
        lbl = "In Dev"
        pw = F["sans_m"].measure(lbl, 9.6) + 20
        cv.raw(
            f'<rect x="{px:.1f}" y="10.5" width="{pw:.1f}" height="17" rx="8.5" '
            f'fill="{c["surface"]}" stroke="{c["border"]}"/>'
            f'<circle cx="{px + 8.5:.1f}" cy="19" r="2.6" fill="{c["accent"]}"/>'
        )
        cv.text(F["sans_m"], lbl, px + 14.5, 22.3, 9.6, c["muted"])
        cv.text(F["sans_r"], "Techcomfest", w - 34, 23.2, 11.0, c["muted"], anchor="end")
    else:
        badge_col = c["accent"] if p.get("badge_accent") else c["muted"]
        badge_f = F["sans_sb"] if p.get("badge_accent") else F["sans_r"]
        badge_w = cv.text(badge_f, p["badge"], w - 34, 23.2, 11.0, badge_col, anchor="end")
        cv.text(F["sans_r"], "·", w - 34 - badge_w - 6, 23.2, 11.0, c["muted"], anchor="end")
        cv.text(F["sans_r"], p["year"], w - 34 - badge_w - 15, 23.2, 11.0, c["muted"], anchor="end")

    cv.raw(arrow_ne(w - 25, 14.5, c["ink"], 8.5, 1.45))

    # Single crisp editorial description line (zero awkward orphan wraps)
    cv.text(F["sans_r"], p["desc"], 18, 63, 12.6, c["muted"], ls=-0.08)

    # Hairline Metrics Proof Pair
    my = 79
    cv.raw(f'<line x1="18" y1="{my}" x2="{w - 18}" y2="{my}" stroke="{c["border"]}" stroke-width="1"/>')
    cv.raw(f'<line x1="18" y1="{my + 45}" x2="{w - 18}" y2="{my + 45}" stroke="{c["border"]}" stroke-width="1"/>')
    cv.raw(f'<line x1="{w / 2:.1f}" y1="{my + 8}" x2="{w / 2:.1f}" y2="{my + 37}" stroke="{c["border"]}" stroke-width="1"/>')

    cv.text(F["sans_r"], p["m1_label"], 18, my + 17, 9.8, c["muted"])
    cv.text(F["sans_sb"], p["m1_value"], 18, my + 34, 12.0, c["ink"], ls=-0.18)

    cv.text(F["sans_r"], p["m2_label"], w / 2 + 16, my + 17, 9.8, c["muted"])
    cv.text(F["sans_sb"], p["m2_value"], w / 2 + 16, my + 34, 12.0, c["ink"], ls=-0.18)

    # Clean Stack Footer Line
    cv.text(F["sans_m"], p["stack"], 18, 142.5, 10.6, c["muted"], ls=-0.05)

    return f'''<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <clipPath id="{s}cl"><rect width="{w}" height="{h}" rx="15"/></clipPath>
    {"".join(cv.defs)}
  </defs>
  <g clip-path="url(#{s}cl)">
    <rect width="{w}" height="{h}" fill="{c["surface"]}"/>
    {"".join(cv.body)}
  </g>
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="14.5" stroke="{c["border"]}"/>
</svg>'''


def render_stack(F: dict, dark: bool) -> str:
    c = palette(dark)
    s = "stD" if dark else "stL"
    w, h = 880, 212
    cv = SvgCanvas(s)
    col_w = w / 4.0

    for i, (code, label, items) in enumerate(STACK_LAYERS):
        x0 = i * col_w
        if i > 0:
            cv.raw(f'<line x1="{x0:.1f}" y1="0" x2="{x0:.1f}" y2="{h}" stroke="{c["border"]}" stroke-width="1"/>')

        cv.text(F["sans_sb"], label, x0 + 20, 30, 12.6, c["ink"], ls=-0.2)
        cv.text(F["sans_sb"], code, x0 + col_w - 20, 30, 11.2, c["accent"], anchor="end")
        cv.raw(
            f'<line x1="{x0 + 20:.1f}" y1="42" x2="{x0 + col_w - 20:.1f}" y2="42" stroke="{c["border"]}" stroke-width="1"/>'
        )

        iy = 55
        for item in items:
            cv.raw(
                f'<rect x="{x0 + 20:.1f}" y="{iy}" width="{col_w - 40:.1f}" height="24" rx="7" '
                f'fill="{c["bg"]}" stroke="{c["border"]}"/>'
            )
            cv.text(F["sans_m"], item, x0 + 30, iy + 15.8, 10.9, c["ink"], ls=-0.1)
            iy += 30

    return f'''<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <clipPath id="{s}cl"><rect width="{w}" height="{h}" rx="16"/></clipPath>
    {"".join(cv.defs)}
  </defs>
  <g clip-path="url(#{s}cl)">
    <rect width="{w}" height="{h}" fill="{c["surface"]}"/>
    {"".join(cv.body)}
  </g>
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="15.5" stroke="{c["border"]}"/>
</svg>'''


def render_footer(F: dict, dark: bool) -> str:
    c = palette(dark)
    s = "fD" if dark else "fL"
    w, h = 880, 186
    cv = SvgCanvas(s)

    # Top editorial hairline & bar
    cv.raw(rdr_monogram(32, 22, 16, c["ink"]))
    rw = cv.text(F["sans_sb"], "raihandaris", 62, 34.5, 13.5, c["ink"], ls=-0.25)
    cv.text(F["sans_r"], ".web.id", 62 + rw, 34.5, 13.5, c["muted"], ls=-0.15)

    cv.text(
        F["sans_r"],
        "Build. Learn. Explore.  ·  Jakarta & Tangerang (UTC+7)",
        w - 32,
        34.0,
        11.2,
        c["muted"],
        ls=-0.05,
        anchor="end",
    )

    # Dramatic 6-layer 2px 8x8 Ordered Bayer Alpine Ridges (mirrors Footer.tsx)
    mountain = bayer_alpine_svg(
        0,
        54,
        w,
        132,
        variant="footer",
        fg_color=c["bayer_fg"],
        accent_color=c["bayer_accent"],
        dot=2,
        feather_bottom=False,
    )

    return f'''<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <clipPath id="{s}cl"><rect width="{w}" height="{h}" rx="18"/></clipPath>
    {"".join(cv.defs)}
  </defs>
  <g clip-path="url(#{s}cl)">
    <rect width="{w}" height="{h}" fill="{c["bg"]}"/>
    {mountain}
    {"".join(cv.body)}
  </g>
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="17.5" stroke="{c["border"]}"/>
</svg>'''


def write_svg(name: str, content: str):
    path = os.path.join(ASSETS_DIR, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    kb = len(content.encode("utf-8")) / 1024
    print(f"  wrote {name:<32} ({kb:5.1f} KB)")


def main():
    os.makedirs(ASSETS_DIR, exist_ok=True)
    F = ensure_fonts()
    print("Generating brand SVGs:")
    for dark, th in [(True, "dark"), (False, "light")]:
        write_svg(f"hero-{th}.svg", render_hero(F, dark))
        write_svg(f"pill-portfolio-{th}.svg", render_pill(F, dark, "pf", "Portfolio", "raihandaris.web.id", primary=True))
        write_svg(f"pill-github-{th}.svg", render_pill(F, dark, "gh", "GitHub", "github.com/masean24"))
        write_svg(f"pill-linkedin-{th}.svg", render_pill(F, dark, "li", "LinkedIn", "in/raihan-daris"))
        write_svg(f"pill-email-{th}.svg", render_pill(F, dark, "em", "Email", "hello@raihandaris.web.id"))
        write_svg(f"section-work-{th}.svg", render_section_header(F, dark, "wk", "Selected work, built and shipped.", "05 featured · Backend & Full-Stack"))
        write_svg(f"section-stack-{th}.svg", render_section_header(F, dark, "st", "Tools I build with daily.", "4 system layers"))
        write_svg(f"section-activity-{th}.svg", render_section_header(F, dark, "ac", "Engineering activity.", "Auto-updated every 12h"))
        for p in PROJECTS:
            write_svg(f"card-{p['slug']}-{th}.svg", render_project_card(F, dark, p))
        write_svg(f"stack-{th}.svg", render_stack(F, dark))
        write_svg(f"footer-{th}.svg", render_footer(F, dark))


if __name__ == "__main__":
    main()
