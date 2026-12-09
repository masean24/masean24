#!/usr/bin/env python3
"""Auto-updates masean24 profile telemetry SVGs (stats, langs, and repo count card)
with crisp vector-path typography using GitHub API + fontTools.
"""

import json
import os
import re
import tempfile
import urllib.request
from collections import Counter
from datetime import date, timedelta

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

USERNAME = os.environ.get("GITHUB_USERNAME", "masean24")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(REPO_ROOT, "assets")
FONT_CACHE_DIR = os.environ.get("FONT_CACHE_DIR", os.path.join(tempfile.gettempdir(), "masean24-fonts"))

FONT_URLS = {
    "SpaceGrotesk-VF.ttf": "https://raw.githubusercontent.com/google/fonts/main/ofl/spacegrotesk/SpaceGrotesk%5Bwght%5D.ttf",
    "PlusJakartaSans-VF.ttf": "https://raw.githubusercontent.com/google/fonts/main/ofl/plusjakartasans/PlusJakartaSans%5Bwght%5D.ttf",
    "JetBrainsMono-VF.ttf": "https://raw.githubusercontent.com/google/fonts/main/ofl/jetbrainsmono/JetBrainsMono%5Bwght%5D.ttf",
}

LANG_GROUPS = {
    "Python": ("Python / ML", "#F97316"),
    "Jupyter Notebook": ("Python / ML", "#F97316"),
    "TypeScript": ("TypeScript", "#3B82F6"),
    "JavaScript": ("JavaScript", "#EAB308"),
    "Dart": ("Dart & Kotlin", "#10B981"),
    "Kotlin": ("Dart & Kotlin", "#10B981"),
    "HTML": ("HTML / CSS", "#8B5CF6"),
    "CSS": ("HTML / CSS", "#8B5CF6"),
}


def int_path(d):
    return re.sub(r"-?\d+\.\d+", lambda m: str(int(round(float(m.group(0))))), d)


class VectorFont:
    def __init__(self, key, ttfont):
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

    def raw_glyph(self, gname):
        if gname not in self._raw:
            pen = SVGPathPen(self.glyph_set)
            if gname in self.glyph_set:
                self.glyph_set[gname].draw(pen)
            self._raw[gname] = int_path(pen.getCommands())
        return self._raw[gname]

    def measure(self, text, size, ls=0.0):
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
    def __init__(self, prefix):
        self.prefix = prefix
        self.glyphs = {}
        self.defs = []
        self.body = []

    def _gid(self, vf, gn):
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

    def raw(self, s):
        self.body.append(s)

    def text(self, vf, txt, x, y, size, fill, ls=0.0, anchor="start"):
        scale = size / vf.upem
        tw = vf.measure(txt, size, ls)
        cur = x - tw / 2.0 if anchor == "middle" else (x - tw if anchor == "end" else x)
        uses = []
        prev = None
        for ch in txt:
            gn = vf.cmap.get(ord(ch)) or vf.cmap.get(ord(" "))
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
            self.body.append(f'<g transform="translate(0,{y:.1f}) scale({s},-{s})" fill="{fill}">{"".join(uses)}</g>')
        return tw


def ensure_fonts():
    os.makedirs(FONT_CACHE_DIR, exist_ok=True)
    for fname, url in FONT_URLS.items():
        path = os.path.join(FONT_CACHE_DIR, fname)
        if not os.path.exists(path):
            urllib.request.urlretrieve(url, path)

    def inst(key, fn, wght):
        f = TTFont(os.path.join(FONT_CACHE_DIR, fn))
        f = instantiateVariableFont(f, {"wght": wght}, inplace=True)
        return VectorFont(key, f)

    return {
        "grotesk_b": inst("gb", "SpaceGrotesk-VF.ttf", 700),
        "sans_r": inst("jr", "PlusJakartaSans-VF.ttf", 400),
        "mono_r": inst("mr", "JetBrainsMono-VF.ttf", 400),
        "mono_sb": inst("ms", "JetBrainsMono-VF.ttf", 600),
    }


def api_request(url, payload=None):
    headers = {"User-Agent": "masean24-profile-updater", "Accept": "application/vnd.github+json"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    if data:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def compute_streaks(days):
    """days: list of (date_str, count) sorted ascending."""
    longest = 0
    run = 0
    for _, cnt in days:
        if cnt > 0:
            run += 1
            longest = max(longest, run)
        else:
            run = 0

    by_date = {d: c for d, c in days}
    today = date.today()
    cur = 0
    cursor = today if by_date.get(today.isoformat(), 0) > 0 else today - timedelta(days=1)
    while by_date.get(cursor.isoformat(), 0) > 0:
        cur += 1
        cursor -= timedelta(days=1)
    return cur, longest


def fetch_github_stats():
    user = api_request(f"https://api.github.com/users/{USERNAME}")
    public_repos = int(user.get("public_repos", 0))

    repos = api_request(f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner")
    lang_counts = Counter()
    lang_colors = {}
    for repo in repos:
        if repo.get("fork"):
            continue
        lang = repo.get("language")
        if not lang:
            continue
        label, color = LANG_GROUPS.get(lang, (lang, "#94A3B8"))
        lang_counts[label] += 1
        lang_colors[label] = color

    top_raw = lang_counts.most_common(4)
    total = sum(v for _, v in top_raw) or 1
    pcts = [round(v * 100 / total) for _, v in top_raw]
    if pcts:
        pcts[0] += 100 - sum(pcts)
    langs = [(name, pct, lang_colors[name]) for (name, _), pct in zip(top_raw, pcts)]

    cur_streak, best_streak = None, None
    total_contribs = None
    if TOKEN:
        query = """
        query($login: String!) {
          user(login: $login) {
            contributionsCollection {
              contributionCalendar {
                totalContributions
                weeks { contributionDays { date contributionCount } }
              }
            }
          }
        }
        """
        res = api_request("https://api.github.com/graphql", {"query": query, "variables": {"login": USERNAME}})
        cal = res["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        total_contribs = int(cal["totalContributions"])
        days = [
            (d["date"], int(d["contributionCount"]))
            for w in cal["weeks"]
            for d in w["contributionDays"]
        ]
        cur_streak, best_streak = compute_streaks(days)

    return {
        "repos": public_repos,
        "streak": f"{cur_streak}d" if cur_streak is not None else "—",
        "best": f"{best_streak}d" if best_streak is not None else "—",
        "contribs": total_contribs,
        "langs": langs or [("TypeScript", 50, "#3B82F6"), ("Python / ML", 50, "#F97316")],
    }


def palette(dark):
    if dark:
        return dict(
            bg="#0D1117", sub="#161B22", bd="#30363D", div="#21262D",
            fg="#F0F6FC", body="#CBD5E1", muted="#8B949E", ac="#F97316", acs="#FB923C",
            pill_bg="#2B1408", pill_bd="#7C2D12", card_gl="0.18",
        )
    return dict(
        bg="#FFFFFF", sub="#F6F8FA", bd="#D0D7DE", div="#E5E7EB",
        fg="#0F172A", body="#334155", muted="#64748B", ac="#EA580C", acs="#EA580C",
        pill_bg="#FFF7ED", pill_bd="#FDBA74", card_gl="0.12",
    )


def arrow_ne(x, y, col, sz=13):
    return f'<path d="M{x:.1f} {y+sz:.1f}L{x+sz:.1f} {y:.1f}M{x+sz*0.3:.1f} {y:.1f}H{x+sz:.1f}V{y+sz*0.7:.1f}" stroke="{col}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>'


def render_stats_svg(F, dark, stats):
    c = palette(dark)
    s = "t5sD" if dark else "t5sL"
    cv = SvgCanvas(s)
    w, h = 430, 164
    header = f"ACTIVITY  ·  {stats['contribs']} / YR" if stats["contribs"] is not None else "ACTIVITY  ·  GITHUB"
    cv.text(F["mono_sb"], header, 28, 36, 12.5, c["muted"], ls=0.9)
    metrics = [
        (str(stats["repos"]), "Repos", c["fg"]),
        (stats["streak"], "Streak", c["ac"]),
        (stats["best"], "Best", c["fg"]),
    ]
    xs = [82, 215, 348]
    for i, ((val, lbl, col), cx) in enumerate(zip(metrics, xs)):
        if i > 0:
            dx = (xs[i - 1] + cx) / 2
            cv.raw(f'<line x1="{dx}" y1="62" x2="{dx}" y2="136" stroke="{c["div"]}" stroke-width="1.2"/>')
        cv.text(F["grotesk_b"], val, cx, 102, 34, col, ls=-0.8, anchor="middle")
        cv.text(F["mono_r"], lbl, cx, 132, 13.5, c["muted"], anchor="middle")
    return f'''<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <radialGradient id="{s}gl" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(215 160) rotate(-90) scale(110 210)"><stop offset="0%" stop-color="#F97316" stop-opacity="{c['card_gl']}"/><stop offset="100%" stop-color="#F97316" stop-opacity="0"/></radialGradient>
    <clipPath id="{s}cl"><rect width="{w}" height="{h}" rx="18"/></clipPath>
    {"".join(cv.defs)}
  </defs>
  <g clip-path="url(#{s}cl)">
    <rect width="{w}" height="{h}" fill="{c['bg']}"/>
    <rect width="{w}" height="{h}" fill="url(#{s}gl)"/>
    {"".join(cv.body)}
  </g>
  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="17.5" stroke="{c['bd']}"/>
</svg>'''


def render_langs_svg(F, dark, langs):
    c = palette(dark)
    s = "t5lD" if dark else "t5lL"
    cv = SvgCanvas(s)
    w, h = 430, 164
    cv.text(F["mono_sb"], "TOP LANGUAGES", 28, 36, 12.5, c["muted"], ls=0.9)
    bx, bw = 28, w - 56
    cur = bx
    segs = []
    for _, pct, col in langs:
        sw = bw * (pct / 100.0)
        segs.append(f'<rect x="{cur:.1f}" y="54" width="{sw:.1f}" height="12" fill="{col}"/>')
        cur += sw
    cv.raw(f'<clipPath id="{s}bc"><rect x="{bx}" y="54" width="{bw}" height="12" rx="6"/></clipPath><g clip-path="url(#{s}bc)">{"".join(segs)}</g>')

    coords = [(28, 102), (226, 102), (28, 134), (226, 134)]
    for (name, pct, col), (lx, ly) in zip(langs, coords):
        cv.raw(f'<circle cx="{lx+5}" cy="{ly-5}" r="4.5" fill="{col}"/>')
        cv.text(F["sans_r"], name, lx + 17, ly, 14, c["body"])
        cv.text(F["mono_sb"], f"{pct}%", lx + 176, ly, 13.5, c["muted"], anchor="end")

    return f'''<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>{"".join(cv.defs)}</defs>
  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="17.5" fill="{c['bg']}" stroke="{c['bd']}"/>
  {"".join(cv.body)}
</svg>'''


def render_more_card_svg(F, dark, repos_count):
    c = palette(dark)
    s = "c5moreD" if dark else "c5moreL"
    cv = SvgCanvas(s)
    w, h = 430, 138
    dot = "#FB923C" if dark else "#EA580C"
    cv.raw(f'<circle cx="32" cy="41" r="6.5" fill="{dot}"/>')
    tw = cv.text(F["grotesk_b"], "All repos", 50, 50, 25, c["fg"], ls=-0.6)
    bx = 50 + tw + 12
    b_txt = str(repos_count)
    bw = F["mono_sb"].measure(b_txt, 12.5, 0.5) + 20
    cv.raw(f'<rect x="{bx:.1f}" y="29" width="{bw:.1f}" height="26" rx="13" fill="{c["sub"]}" stroke="{c["bd"]}"/>')
    cv.text(F["mono_sb"], b_txt, bx + bw / 2, 46.5, 12.5, c["acs"], ls=0.5, anchor="middle")
    cv.raw(arrow_ne(w - 42, 31, c["acs"], 13))
    cv.text(F["sans_r"], "Experiments, labs & coursework", 28, 84, 16, c["muted"])
    tx = 28.0
    for tag in ["Python", "ML", "Web"]:
        tww = F["mono_r"].measure(tag, 13) + 20
        cv.raw(f'<rect x="{tx:.1f}" y="100" width="{tww:.1f}" height="26" rx="8" fill="{c["sub"]}" stroke="{c["bd"]}"/>')
        cv.text(F["mono_r"], tag, tx + tww / 2, 117.5, 13, c["body"], anchor="middle")
        tx += tww + 8
    return f'''<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <radialGradient id="{s}gl" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate({w-30} 14) rotate(140) scale(195 115)"><stop offset="0%" stop-color="#F97316" stop-opacity="{c['card_gl']}"/><stop offset="100%" stop-color="#F97316" stop-opacity="0"/></radialGradient>
    <clipPath id="{s}cl"><rect width="{w}" height="{h}" rx="18"/></clipPath>
    {"".join(cv.defs)}
  </defs>
  <g clip-path="url(#{s}cl)">
    <rect width="{w}" height="{h}" fill="{c['pill_bg']}"/>
    <rect width="{w}" height="{h}" fill="url(#{s}gl)"/>
    {"".join(cv.body)}
  </g>
  <rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="17.5" stroke="{c['pill_bd']}" stroke-dasharray="6 5"/>
</svg>'''


def main():
    stats = fetch_github_stats()
    F = ensure_fonts()
    os.makedirs(ASSETS_DIR, exist_ok=True)
    for dark, th in [(True, "dark"), (False, "light")]:
        with open(os.path.join(ASSETS_DIR, f"stats-{th}.svg"), "w", encoding="utf-8") as f:
            f.write(render_stats_svg(F, dark, stats))
        with open(os.path.join(ASSETS_DIR, f"langs-{th}.svg"), "w", encoding="utf-8") as f:
            f.write(render_langs_svg(F, dark, stats["langs"]))
        with open(os.path.join(ASSETS_DIR, f"card-more-{th}.svg"), "w", encoding="utf-8") as f:
            f.write(render_more_card_svg(F, dark, stats["repos"]))
    print("Updated telemetry SVGs:", stats)


if __name__ == "__main__":
    main()
