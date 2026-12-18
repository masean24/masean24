#!/usr/bin/env python3
"""Auto-updates masean24 profile telemetry SVGs (stats, langs, and card 06 All repositories)
matching the Swiss Editorial palette & typography of https://raihandaris.web.id.
"""

import json
import os
import re
import urllib.request
from collections import Counter
from datetime import date, timedelta

from svg_kit import ASSETS_DIR, SvgCanvas, arrow_ne, ensure_fonts, palette

USERNAME = os.environ.get("GITHUB_USERNAME", "masean24")
TOKEN = os.environ.get("GITHUB_TOKEN", "")

LANG_GROUPS = {
    "TypeScript": "TypeScript",
    "JavaScript": "JavaScript",
    "Python": "Python / ML",
    "Jupyter Notebook": "Python / ML",
    "Dart": "Dart & Kotlin",
    "Kotlin": "Dart & Kotlin",
    "HTML": "HTML / CSS",
    "CSS": "HTML / CSS",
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


def fetch_public_contributions_fallback():
    """Reads GitHub's public contributions HTML fragment when GITHUB_TOKEN isn't set."""
    url = f"https://github.com/users/{USERNAME}/contributions"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    html = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", errors="ignore")
    m = re.search(r"([\d,]+)\s+contributions?\s+in\s+the\s+last\s+year", html)
    total = int(m.group(1).replace(",", "")) if m else None
    cells = re.findall(
        r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*id="([^"]+)"[^>]*data-level="(\d+)"', html
    )
    tips = dict(re.findall(r'for="([^"]+)"[^>]*>([^<]+)<', html))
    days = []
    for dt, cid, lvl in cells:
        tip = tips.get(cid, "")
        cm = re.search(r"(\d+)\s+contribution", tip)
        cnt = int(cm.group(1)) if cm else (0 if int(lvl) == 0 else 1)
        days.append((dt, cnt))
    days.sort()
    cur, best = compute_streaks(days) if days else (None, None)
    return total, cur, best


def fetch_github_stats():
    user = api_request(f"https://api.github.com/users/{USERNAME}")
    public_repos = int(user.get("public_repos", 0))

    repos = api_request(f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner")
    lang_counts = Counter()
    for repo in repos:
        if repo.get("fork"):
            continue
        lang = repo.get("language")
        if not lang:
            continue
        lang_counts[LANG_GROUPS.get(lang, lang)] += 1

    top_raw = lang_counts.most_common(4)
    total = sum(v for _, v in top_raw) or 1
    pcts = [round(v * 100 / total) for _, v in top_raw]
    if pcts:
        pcts[0] += 100 - sum(pcts)
    langs = [(name, pct) for (name, _), pct in zip(top_raw, pcts)]

    cur_streak, best_streak, total_contribs = None, None, None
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
        res = api_request(
            "https://api.github.com/graphql", {"query": query, "variables": {"login": USERNAME}}
        )
        cal = res["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        total_contribs = int(cal["totalContributions"])
        days = [
            (d["date"], int(d["contributionCount"]))
            for w in cal["weeks"]
            for d in w["contributionDays"]
        ]
        cur_streak, best_streak = compute_streaks(days)
    else:
        try:
            total_contribs, cur_streak, best_streak = fetch_public_contributions_fallback()
        except Exception as exc:
            print("Public contribution fallback skipped:", exc)

    return {
        "repos": public_repos,
        "streak": f"{cur_streak}d" if cur_streak is not None else "—",
        "best": f"{best_streak}d" if best_streak is not None else "—",
        "contribs": total_contribs,
        "langs": langs or [("Python / ML", 40), ("TypeScript", 30), ("JavaScript", 20), ("Other", 10)],
    }


def render_stats_svg(F, dark, stats):
    c = palette(dark)
    s = "stD" if dark else "stL"
    cv = SvgCanvas(s)
    w, h = 432, 162

    cv.raw(f'<rect width="{w}" height="38" fill="{c["tab"]}"/>')
    cv.raw(f'<line x1="0" y1="38" x2="{w}" y2="38" stroke="{c["border"]}" stroke-width="1"/>')
    cv.text(F["sans_sb"], "GitHub Activity", 20, 23.5, 12.2, c["ink"], ls=-0.15)
    sub_hdr = f"{stats['contribs']} contribs / yr" if stats["contribs"] is not None else "Live telemetry"
    cv.text(F["mono_r"], sub_hdr, w - 20, 23.0, 10.2, c["muted"], anchor="end")

    metrics = [
        (str(stats["repos"]), "Public Repos", c["ink"]),
        (stats["streak"], "Current Streak", c["accent"]),
        (stats["best"], "Longest Streak", c["ink"]),
    ]
    col_w = w / 3.0
    for i, (val, lbl, col) in enumerate(metrics):
        cx = i * col_w + col_w / 2.0
        if i > 0:
            dx = i * col_w
            cv.raw(f'<line x1="{dx:.1f}" y1="56" x2="{dx:.1f}" y2="144" stroke="{c["border"]}" stroke-width="1"/>')
        cv.text(F["sans_sb"], val, cx, 102, 33, col, ls=-1.1, anchor="middle")
        cv.text(F["sans_r"], lbl, cx, 128, 11.2, c["muted"], anchor="middle")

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


def render_langs_svg(F, dark, langs):
    c = palette(dark)
    s = "lgD" if dark else "lgL"
    cv = SvgCanvas(s)
    w, h = 432, 162
    ramp = c["lang_ramp"]

    cv.raw(f'<rect width="{w}" height="38" fill="{c["tab"]}"/>')
    cv.raw(f'<line x1="0" y1="38" x2="{w}" y2="38" stroke="{c["border"]}" stroke-width="1"/>')
    cv.text(F["sans_sb"], "Top Languages", 20, 23.5, 12.2, c["ink"], ls=-0.15)
    cv.text(F["mono_r"], "by public repo", w - 20, 23.0, 10.2, c["muted"], anchor="end")

    bx, bw, by, bh = 20, w - 40, 58, 10
    cur = float(bx)
    segs = []
    for idx, (_, pct) in enumerate(langs):
        col = ramp[idx % len(ramp)]
        sw = bw * (pct / 100.0)
        segs.append(f'<rect x="{cur:.1f}" y="{by}" width="{sw:.1f}" height="{bh}" fill="{col}"/>')
        cur += sw
    cv.raw(
        f'<clipPath id="{s}bc"><rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="5"/></clipPath>'
        f'<g clip-path="url(#{s}bc)">{"".join(segs)}</g>'
    )

    coords = [(20, 102), (228, 102), (20, 134), (228, 134)]
    for idx, ((name, pct), (lx, ly)) in enumerate(zip(langs, coords)):
        col = ramp[idx % len(ramp)]
        cv.raw(f'<circle cx="{lx + 4.5}" cy="{ly - 4}" r="4.2" fill="{col}"/>')
        cv.text(F["sans_m"], name, lx + 16, ly, 12.6, c["ink"], ls=-0.1)
        cv.text(F["mono_r"], f"{pct}%", lx + 184, ly, 11.4, c["muted"], anchor="end")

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


def render_more_card_svg(F, dark, stats):
    c = palette(dark)
    s = "pc06D" if dark else "pc06L"
    w, h = 432, 156
    cv = SvgCanvas(s)

    # Top 38px Archive Tab Header (identical geometry to cards 01-05)
    cv.raw(f'<rect width="{w}" height="38" fill="{c["stone"]}"/>')
    cv.raw(f'<line x1="0" y1="38" x2="{w}" y2="38" stroke="{c["border_strong"]}" stroke-width="1"/>')

    code_w = cv.text(F["sans_sb"], "06", 18, 23.5, 11.5, c["accent"], ls=0.1)
    cv.text(F["sans_sb"], "All repositories", 18 + code_w + 10, 23.5, 13.0, c["ink"], ls=-0.2)
    cv.text(F["sans_sb"], f"{stats['repos']} public", w - 34, 23.2, 11.0, c["accent"], anchor="end")
    cv.raw(arrow_ne(w - 25, 14.5, c["ink"], 8.5, 1.45))

    cv.text(
        F["sans_r"],
        "Experiments, security tools, ML notebooks & ITPLN coursework.",
        18,
        63,
        12.6,
        c["muted"],
        ls=-0.08,
    )

    my = 79
    cv.raw(f'<line x1="18" y1="{my}" x2="{w - 18}" y2="{my}" stroke="{c["border"]}" stroke-width="1"/>')
    cv.raw(f'<line x1="18" y1="{my + 45}" x2="{w - 18}" y2="{my + 45}" stroke="{c["border"]}" stroke-width="1"/>')
    cv.raw(f'<line x1="{w / 2:.1f}" y1="{my + 8}" x2="{w / 2:.1f}" y2="{my + 37}" stroke="{c["border"]}" stroke-width="1"/>')

    contribs_val = f"{stats['contribs']} / yr" if stats["contribs"] is not None else f"{stats['repos']} repos"
    cv.text(F["sans_r"], "Annual Activity", 18, my + 17, 9.8, c["muted"])
    cv.text(F["sans_sb"], contribs_val, 18, my + 34, 12.0, c["ink"], ls=-0.18)

    streak_val = f"{stats['streak']} · {stats['best']} best" if stats["streak"] != "—" else "Live sync"
    cv.text(F["sans_r"], "Consistency", w / 2 + 16, my + 17, 9.8, c["muted"])
    cv.text(F["sans_sb"], streak_val, w / 2 + 16, my + 34, 12.0, c["ink"], ls=-0.18)

    cv.text(F["mono_r"], "github.com/masean24?tab=repositories", 18, 142.5, 10.2, c["muted"], ls=-0.05)

    return f'''<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <clipPath id="{s}cl"><rect width="{w}" height="{h}" rx="15"/></clipPath>
    {"".join(cv.defs)}
  </defs>
  <g clip-path="url(#{s}cl)">
    <rect width="{w}" height="{h}" fill="{c["bg"]}"/>
    {"".join(cv.body)}
  </g>
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="14.5" stroke="{c["border_strong"]}" stroke-dasharray="5 4"/>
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
            f.write(render_more_card_svg(F, dark, stats))
    print("Updated telemetry SVGs:", stats)


if __name__ == "__main__":
    main()
