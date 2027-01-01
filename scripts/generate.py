#!/usr/bin/env python3
"""
Pixel Studio GitHub Profile Generator
Generates animated and live-updated Pixel Studio SVGs for codesbyashmit/codesbyashmit.
"""

import base64
import io
import json
import math
import os
import re
import urllib.request
from datetime import datetime, timezone, timedelta
from html import escape

try:
    from PIL import Image
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

USERNAME = os.environ.get("GITHUB_USERNAME", "codesbyashmit")
DISPLAY_NAME = "Ashmit Kumar"
LOCATION = "India"
UNIVERSITY = "Quantum University"
BIO_LINE1 = "B.Tech CSE @ Quantum University · Full-Stack & Systems Builder."
BIO_LINE2 = "Someone who codes for the love of the game."
ASSETS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")

# 5x7 Pixel Bitmap Font (uppercase, digits, punctuation)
FONT_5X7 = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01111", "10000", "10000", "10111", "10001", "10001", "01111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "J": ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "0": ["01110", "10011", "10101", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["01110", "10000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
    ">": ["10000", "01000", "00100", "00010", "00100", "01000", "10000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    ",": ["00000", "00000", "00000", "00000", "00100", "00100", "01000"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def render_pixel_text(text: str, x: float, y: float, scale: float = 3.0, fill: str = "#f0f6fc", spacing: int = 1) -> tuple[str, float]:
    """Render text as SVG pixel <path> and return (svg_element, total_width)."""
    text = text.upper()
    rects = []
    cursor_x = x
    for ch in text:
        glyph = FONT_5X7.get(ch, FONT_5X7[" "])
        width_cols = 3 if ch in (".", ",", " ") else 5
        for r_idx, row in enumerate(glyph):
            for c_idx in range(width_cols):
                if c_idx < len(row) and row[c_idx] == "1":
                    rx = cursor_x + c_idx * scale
                    ry = y + r_idx * scale
                    rects.append(f"M{rx:.1f},{ry:.1f}h{scale:.1f}v{scale:.1f}h-{scale:.1f}z")
        cursor_x += (width_cols + spacing) * scale
    total_w = max(0.0, cursor_x - x - spacing * scale)
    if not rects:
        return "", 0.0
    path_d = "".join(rects)
    return f'<path d="{path_d}" fill="{fill}"/>', total_w


def fetch_json(url: str) -> dict | list | None:
    headers = {"User-Agent": "PixelStudio-Readme-Generator"}
    token = os.environ.get("GITHUB_TOKEN")
    if token and "api.github.com" in url:
        headers["Authorization"] = f"Bearer {token}"
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=12) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None


def fetch_text(url: str) -> str | None:
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=12) as resp:
            return resp.read().decode("utf-8", errors="ignore")
    except Exception:
        return None


def fetch_github_data() -> dict:
    user = fetch_json(f"https://api.github.com/users/{USERNAME}") or {}
    repos = fetch_json(f"https://api.github.com/users/{USERNAME}/repos?sort=updated&per_page=100") or []
    pr_search = fetch_json(f"https://api.github.com/search/issues?q=author:{USERNAME}+type:pr") or {}
    events = fetch_json(f"https://api.github.com/users/{USERNAME}/events/public?per_page=30") or []

    total_stars = sum(r.get("stargazers_count", 0) for r in repos if isinstance(r, dict))
    pr_count = pr_search.get("total_count", 0)

    # Languages count from non-fork repos
    lang_counts: dict[str, int] = {}
    for r in repos:
        if isinstance(r, dict) and not r.get("fork") and r.get("language"):
            lang = r["language"]
            lang_counts[lang] = lang_counts.get(lang, 0) + 1
    top_langs = [k for k, _ in sorted(lang_counts.items(), key=lambda kv: -kv[1])][:5]
    if not top_langs:
        top_langs = ["TypeScript", "Rust", "Python", "JavaScript"]

    # Recent commits from events
    commits = []
    for ev in events:
        if isinstance(ev, dict) and ev.get("type") == "PushEvent":
            repo_short = ev.get("repo", {}).get("name", "").split("/")[-1]
            for c in ev.get("payload", {}).get("commits", []):
                msg = (c.get("message") or "").splitlines()[0].strip()
                if msg:
                    commits.append(f"{repo_short}: {msg}")
    # Fallback / supplement from actual repo commits if public events are sparse
    if len(commits) < 10:
        for r in repos:
            if isinstance(r, dict) and not r.get("fork"):
                rname = r["name"]
                rc = fetch_json(f"https://api.github.com/repos/{USERNAME}/{rname}/commits?per_page=2")
                if isinstance(rc, list):
                    for item in rc:
                        msg = (item.get("commit", {}).get("message") or "").splitlines()[0].strip()
                        if msg:
                            line = f"{rname}: {msg}"
                            if line not in commits:
                                commits.append(line)
            if len(commits) >= 10:
                break

    # Contribution calendar (last 365 days)
    contrib_html = fetch_text(f"https://github.com/users/{USERNAME}/contributions") or ""
    days = re.findall(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d)"', contrib_html)
    days_sorted = sorted(days, key=lambda x: x[0])

    total_year = 0
    m_total = re.search(r"([\d,]+)\s+contributions?\s+in\s+the\s+last\s+year", contrib_html)
    if m_total:
        total_year = int(m_total.group(1).replace(",", ""))

    # Compute streaks from contribution levels (level > 0 means active day)
    best_streak = 0
    cur_run = 0
    for _, lvl in days_sorted:
        if int(lvl) > 0:
            cur_run += 1
            best_streak = max(best_streak, cur_run)
        else:
            cur_run = 0

    current_streak = 0
    for _, lvl in reversed(days_sorted):
        if int(lvl) > 0:
            current_streak += 1
        else:
            # Allow today to be 0 if yesterday was active
            if current_streak == 0 and days_sorted and days_sorted[-1][1] == "0":
                continue
            break

    # Fallback if scraping failed
    if not days_sorted:
        days_sorted = [("2026-01-01", "1")] * 182
        total_year = max(total_year, 120)
        best_streak = max(best_streak, 12)

    # Last 7 days additions / deletions across recently pushed non-fork repos
    ist = timezone(timedelta(hours=5, minutes=30))
    now_ist = datetime.now(ist)
    day_keys = [(now_ist - timedelta(days=6 - i)).strftime("%Y-%m-%d") for i in range(7)]
    day_labels = [(now_ist - timedelta(days=6 - i)).strftime("%a").upper() for i in range(7)]
    daily_stats = {dk: {"add": 0, "del": 0} for dk in day_keys}

    since_utc = (datetime.now(timezone.utc) - timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
    commits_checked = 0
    repos_by_push = sorted(
        [r for r in repos if isinstance(r, dict) and not r.get("fork")],
        key=lambda r: r.get("pushed_at", ""),
        reverse=True,
    )
    for r in repos_by_push:
        if r.get("pushed_at", "") < day_keys[0]:
            break
        rname = r["name"]
        cs = fetch_json(f"https://api.github.com/repos/{USERNAME}/{rname}/commits?since={since_utc}&per_page=20")
        if not isinstance(cs, list):
            continue
        for c in cs:
            if not isinstance(c, dict) or not c.get("url"):
                continue
            det = fetch_json(c["url"])
            if not isinstance(det, dict):
                continue
            st = det.get("stats", {})
            c_date = (det.get("commit", {}).get("author", {}).get("date") or "")[:10]
            if c_date in daily_stats:
                daily_stats[c_date]["add"] += int(st.get("additions", 0))
                daily_stats[c_date]["del"] += int(st.get("deletions", 0))
            else:
                daily_stats[day_keys[-1]]["add"] += int(st.get("additions", 0))
                daily_stats[day_keys[-1]]["del"] += int(st.get("deletions", 0))
            commits_checked += 1
            if commits_checked >= 25:
                break
        if commits_checked >= 25:
            break

    total_add_7d = sum(v["add"] for v in daily_stats.values())
    total_del_7d = sum(v["del"] for v in daily_stats.values())

    return {
        "followers": user.get("followers", 3),
        "public_repos": user.get("public_repos", 22),
        "avatar_url": user.get("avatar_url", f"https://avatars.githubusercontent.com/u/139452863?v=4"),
        "stars": total_stars,
        "prs": pr_count,
        "commits_year": total_year,
        "best_streak": best_streak,
        "current_streak": current_streak,
        "top_langs": top_langs,
        "recent_commits": commits[:10],
        "days": days_sorted,
        "repos_map": {r["name"]: r for r in repos if isinstance(r, dict)},
        "daily_lines": [(day_labels[i], daily_stats[day_keys[i]]["add"], daily_stats[day_keys[i]]["del"]) for i in range(7)],
        "total_add_7d": total_add_7d,
        "total_del_7d": total_del_7d,
    }


def fetch_weather() -> dict:
    """Fetch live weather for Roorkee / Dehradun, India via Open-Meteo."""
    data = fetch_json(
        "https://api.open-meteo.com/v1/forecast?latitude=29.8543&longitude=77.8880&current=temperature_2m,weather_code,is_day"
    )
    if isinstance(data, dict) and "current" in data:
        cur = data["current"]
        return {
            "is_day": bool(cur.get("is_day", 1)),
            "code": int(cur.get("weather_code", 0)),
            "temp": cur.get("temperature_2m", 22),
        }
    return {"is_day": True, "code": 1, "temp": 22}


def format_compact(n: int) -> str:
    if n >= 1000:
        val = n / 1000.0
        return f"{val:.1f}K" if val < 10 else f"{int(round(val))}K"
    return str(n)


def generate_header_svg(data: dict, weather: dict) -> str:
    ist = timezone(timedelta(hours=5, minutes=30))
    now = datetime.now(ist)
    hour_angle = ((now.hour % 12) + now.minute / 60.0) * 30.0
    min_angle = now.minute * 6.0

    # Sky colors based on live weather & day/night
    is_day = weather["is_day"]
    w_code = weather["code"]
    is_rain = w_code in (51, 53, 55, 61, 63, 65, 80, 81, 82, 95, 96, 99)
    if not is_day:
        sky_color = "#162038"
    elif is_rain:
        sky_color = "#4b5d73"
    else:
        sky_color = "#4a89dc"

    # Wallpaper vertical stripes
    stripes = []
    for sx in range(0, 840, 28):
        col = "#151f32" if (sx // 28) % 2 == 0 else "#19243a"
        stripes.append(f'<rect x="{sx}" y="0" width="28" height="340" fill="{col}"/>')
    stripes_svg = "\n    ".join(stripes)

    # Floor planks
    planks = ['<rect x="0" y="340" width="840" height="80" fill="#3a2618"/>']
    for py in (356, 372, 388, 404):
        planks.append(f'<rect x="0" y="{py}" width="840" height="2" fill="#291a10"/>')
    for px, py in [(120, 340), (340, 356), (580, 340), (220, 372), (490, 388), (710, 372)]:
        planks.append(f'<rect x="{px}" y="{py}" width="2" height="16" fill="#291a10"/>')
    planks_svg = "\n    ".join(planks)

    # Nameplate pixel text
    name_svg, name_w = render_pixel_text(DISPLAY_NAME, 0, 0, scale=3.2, fill="#1a1715", spacing=1)
    plate_w = max(260, name_w + 36)
    plate_x = (840 - plate_w) / 2
    name_tx = plate_x + (plate_w - name_w) / 2
    name_ty = 38 + (46 - 7 * 3.2) / 2

    # Books on top shelf (one per top language)
    lang_colors = {
        "TypeScript": ("#3178c6", "#589be0"),
        "Rust": ("#c96a42", "#e38b64"),
        "Python": ("#eab308", "#fde047"),
        "JavaScript": ("#d97706", "#fbbf24"),
        "C": ("#2563eb", "#60a5fa"),
        "C++": ("#1d4ed8", "#3b82f6"),
        "Go": ("#06b6d4", "#67e8f9"),
        "HTML": ("#dc2626", "#f87171"),
        "CSS": ("#7c3aed", "#a78bfa"),
    }
    books_svg = []
    bx = 646
    for i, lang in enumerate(data["top_langs"][:5]):
        c1, c2 = lang_colors.get(lang, ("#22c55e", "#4ade80"))
        bh = 34 if i % 2 == 0 else 28
        bw = 18 if i % 2 == 0 else 14
        by = 176 - bh
        books_svg.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" fill="{c1}"/>')
        books_svg.append(f'<rect x="{bx}" y="{by+4}" width="{bw}" height="4" fill="{c2}"/>')
        bx += bw + 4

    # Monitor commit lines (fetch up to 10 for smooth continuous scroll)
    commits_list = data["recent_commits"][:10]
    if not commits_list:
        commits_list = ["codesbyashmit: update profile"]
    line_h = 17
    loop_h = len(commits_list) * line_h
    commit_lines = []
    for copy_idx in range(2):
        for i, line in enumerate(commits_list):
            cy = 142 + (copy_idx * len(commits_list) + i) * line_h
            short = escape(line[:43] + ("…" if len(line) > 43 else ""))
            commit_lines.append(
                f'<text x="314" y="{cy}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" '
                f'font-size="9.5" fill="#4ade80">{short}</text>'
            )
    scroll_dur = max(14, len(commits_list) * 2.4)

    # Weather elements inside window
    if is_day and not is_rain:
        celestial = '<rect x="155" y="98" width="22" height="22" fill="#facc15"/><rect x="159" y="94" width="14" height="30" fill="#facc15"/><rect x="151" y="102" width="30" height="14" fill="#facc15"/>'
    elif not is_day:
        celestial = '<rect x="158" y="98" width="16" height="16" fill="#fef08a"/><rect x="164" y="98" width="10" height="10" fill="#162038"/>'
    else:
        celestial = '<rect x="145" y="104" width="34" height="12" fill="#94a3b8"/>'

    # Clock hands
    hx = 695 + 11 * math.sin(math.radians(hour_angle))
    hy = 68 - 11 * math.cos(math.radians(hour_angle))
    mx = 695 + 16 * math.sin(math.radians(min_angle))
    my = 68 - 16 * math.cos(math.radians(min_angle))

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 420" width="100%">
  <style>
    @keyframes scrollCommits {{
      0% {{ transform: translateY(0px); }}
      100% {{ transform: translateY(-{loop_h}px); }}
    }}
    .commit-scroll {{
      animation: scrollCommits {scroll_dur:.1f}s linear infinite;
    }}
  </style>
  <defs>
    <clipPath id="roomClip">
      <rect x="0" y="0" width="840" height="420" rx="16"/>
    </clipPath>
    <clipPath id="winClip">
      <rect x="74" y="82" width="136" height="126"/>
    </clipPath>
    <clipPath id="screenClip">
      <rect x="306" y="128" width="252" height="130"/>
    </clipPath>
  </defs>
  <g clip-path="url(#roomClip)">
    {stripes_svg}
    {planks_svg}

    <!-- Window -->
    <rect x="68" y="76" width="148" height="138" fill="#0b0f19"/>
    <rect x="74" y="82" width="136" height="126" fill="{sky_color}"/>
    <g clip-path="url(#winClip)">
      {celestial}
      <g>
        <rect x="84" y="100" width="30" height="10" fill="#ffffff" opacity="0.9"/>
        <rect x="90" y="94" width="18" height="6" fill="#ffffff" opacity="0.9"/>
        <animateTransform attributeName="transform" type="translate" values="-20 0; 140 0" dur="18s" repeatCount="indefinite"/>
      </g>
      <g>
        <rect x="110" y="160" width="26" height="8" fill="#ffffff" opacity="0.8"/>
        <rect x="116" y="155" width="14" height="5" fill="#ffffff" opacity="0.8"/>
        <animateTransform attributeName="transform" type="translate" values="-40 0; 120 0" dur="24s" repeatCount="indefinite"/>
      </g>
    </g>
    <!-- Window Panes -->
    <rect x="140" y="82" width="4" height="126" fill="#0b0f19"/>
    <rect x="74" y="143" width="136" height="4" fill="#0b0f19"/>
    <rect x="60" y="214" width="164" height="10" fill="#6e4726"/>

    <!-- Potted Plant -->
    <rect x="128" y="264" width="6" height="44" fill="#16a34a"/>
    <rect x="110" y="268" width="18" height="8" fill="#22c55e"/>
    <rect x="134" y="258" width="20" height="8" fill="#22c55e"/>
    <rect x="114" y="284" width="14" height="8" fill="#22c55e"/>
    <rect x="108" y="308" width="46" height="8" fill="#a35831"/>
    <rect x="114" y="316" width="34" height="24" fill="#8c4a27"/>

    <!-- Nameplate -->
    <rect x="{plate_x:.1f}" y="38" width="{plate_w:.1f}" height="46" fill="#f3efe0" stroke="#0b0f19" stroke-width="4"/>
    <g transform="translate({name_tx:.1f}, {name_ty:.1f})">
      {name_svg}
    </g>

    <!-- Wall Clock -->
    <circle cx="695" cy="68" r="26" fill="#f3efe0" stroke="#0b0f19" stroke-width="4"/>
    <line x1="695" y1="68" x2="{hx:.1f}" y2="{hy:.1f}" stroke="#0b0f19" stroke-width="3" stroke-linecap="square"/>
    <line x1="695" y1="68" x2="{mx:.1f}" y2="{my:.1f}" stroke="#0b0f19" stroke-width="2" stroke-linecap="square"/>
    <circle cx="695" cy="68" r="2.5" fill="#0b0f19"/>

    <!-- Desk Lamp -->
    <polygon points="250,174 282,174 294,226 238,226" fill="#374151"/>
    <rect x="250" y="170" width="32" height="10" fill="#facc15"/>
    <rect x="262" y="226" width="8" height="42" fill="#1f2937"/>
    <rect x="248" y="264" width="36" height="4" fill="#1f2937"/>

    <!-- Monitor -->
    <rect x="298" y="102" width="268" height="166" fill="#334155"/>
    <rect x="306" y="110" width="252" height="150" fill="#0f172a"/>
    <text x="314" y="124" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10" fill="#e2e8f0" font-weight="600">$ git log --oneline</text>
    <g clip-path="url(#screenClip)">
      <g class="commit-scroll">
        {"".join(commit_lines)}
      </g>
    </g>
    <rect x="420" y="268" width="24" height="12" fill="#334155"/>

    <!-- Desk -->
    <rect x="230" y="268" width="380" height="14" fill="#6e4726"/>
    <rect x="248" y="282" width="14" height="58" fill="#54351b"/>
    <rect x="578" y="282" width="14" height="58" fill="#54351b"/>

    <!-- Coffee Mug & Steam -->
    <rect x="572" y="244" width="20" height="24" fill="#f1f5f9"/>
    <rect x="592" y="250" width="6" height="12" fill="#f1f5f9"/>
    <rect x="592" y="253" width="3" height="6" fill="#0f172a" opacity="0.2"/>
    <rect x="577" y="236" width="3" height="5" fill="#cbd5e1">
      <animate attributeName="y" values="238;228;238" dur="2.8s" repeatCount="indefinite"/>
      <animate attributeName="opacity" values="0.7;0.1;0.7" dur="2.8s" repeatCount="indefinite"/>
    </rect>
    <rect x="584" y="234" width="3" height="5" fill="#cbd5e1">
      <animate attributeName="y" values="236;224;236" dur="3.4s" repeatCount="indefinite"/>
      <animate attributeName="opacity" values="0.6;0.1;0.6" dur="3.4s" repeatCount="indefinite"/>
    </rect>

    <!-- Chair -->
    <rect x="444" y="232" width="12" height="56" fill="#334155"/>
    <rect x="398" y="282" width="58" height="10" fill="#1e293b"/>
    <rect x="422" y="292" width="10" height="48" fill="#334155"/>

    <!-- Shelves -->
    <rect x="634" y="176" width="148" height="10" fill="#6e4726"/>
    {"".join(books_svg)}

    <rect x="634" y="246" width="148" height="10" fill="#6e4726"/>
    <!-- 3 Pixel Trophies -->
    <g fill="#eab308">
      <rect x="706" y="226" width="16" height="8"/><rect x="711" y="234" width="6" height="6"/><rect x="708" y="240" width="12" height="6"/>
      <rect x="730" y="226" width="16" height="8"/><rect x="735" y="234" width="6" height="6"/><rect x="732" y="240" width="12" height="6"/>
      <rect x="754" y="226" width="16" height="8"/><rect x="759" y="234" width="6" height="6"/><rect x="756" y="240" width="12" height="6"/>
    </g>

    <!-- Sleeping Cat -->
    <rect x="640" y="328" width="16" height="6" fill="#d97706"/>
    <rect x="656" y="320" width="44" height="20" fill="#e5984b"/>
    <rect x="690" y="308" width="18" height="18" fill="#e5984b"/>
    <rect x="690" y="303" width="5" height="5" fill="#e5984b"/>
    <rect x="703" y="303" width="5" height="5" fill="#e5984b"/>
    <text x="716" y="294" font-family="ui-monospace, monospace" font-size="14" font-weight="bold" fill="#64748b">
      Z
      <animate attributeName="y" values="298;284;298" dur="3s" repeatCount="indefinite"/>
      <animate attributeName="opacity" values="0.9;0.1;0.9" dur="3s" repeatCount="indefinite"/>
    </text>

  </g>
</svg>'''


def generate_normal_avatar(avatar_url: str, x: int, y: int, size: int = 136) -> str:
    """Download avatar and embed as a crisp base64 image inside SVG."""
    b64_data = ""
    mime = "image/jpeg"
    try:
        req = urllib.request.Request(avatar_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=12) as resp:
            raw = resp.read()
            if HAS_PIL:
                img = Image.open(io.BytesIO(raw)).convert("RGB")
                img = img.resize((272, 272), Image.Resampling.LANCZOS)
                buf = io.BytesIO()
                img.save(buf, format="JPEG", quality=92)
                raw = buf.getvalue()
            b64_data = base64.b64encode(raw).decode("ascii")
    except Exception:
        b64_data = ""

    if not b64_data:
        return f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="8" fill="#1e293b" stroke="#f0f6fc" stroke-width="3"/>'

    return (
        f'<defs><clipPath id="avatarClip"><rect x="{x}" y="{y}" width="{size}" height="{size}" rx="8"/></clipPath></defs>'
        f'<image href="data:{mime};base64,{b64_data}" x="{x}" y="{y}" width="{size}" height="{size}" clip-path="url(#avatarClip)" preserveAspectRatio="xMidYMid slice"/>'
        f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="8" fill="none" stroke="#f0f6fc" stroke-width="2.5"/>'
    )


def generate_about_svg(data: dict) -> str:
    hdr_svg, _ = render_pixel_text("> ABOUT", 32, 30, scale=2.2, fill="#3fb950", spacing=1)
    avatar_svg = generate_normal_avatar(data["avatar_url"], x=668, y=34, size=136)
    meta = f"{LOCATION} · {UNIVERSITY} · @{USERNAME} · {data['followers']} followers · {data['public_repos']} repositories"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 206" width="100%">
  <rect x="1" y="1" width="838" height="204" rx="12" fill="#0d1117" stroke="#21262d" stroke-width="1.5"/>
  {hdr_svg}
  <text x="32" y="84" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="24" font-weight="700" fill="#f0f6fc">{escape(DISPLAY_NAME)}</text>
  <text x="32" y="116" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="14" fill="#c9d1d9">{escape(BIO_LINE1)}</text>
  <text x="32" y="138" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="14" fill="#c9d1d9">{escape(BIO_LINE2)}</text>
  <text x="32" y="176" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="12" fill="#8b949e">{escape(meta)}</text>
  {avatar_svg}
</svg>'''


def generate_stats_svg(data: dict) -> str:
    items = [
        (str(data["commits_year"]), "COMMITS"),
        (str(data["prs"]), "PULL REQS"),
        (str(data["stars"]), "STARS"),
        (f"{data['best_streak']}D", "BEST STREAK"),
    ]
    cols = []
    for idx, (val, label) in enumerate(items):
        cx = 36 + idx * 204
        num_svg, _ = render_pixel_text(val, cx, 24, scale=3.2, fill="#f0f6fc", spacing=1)
        cols.append(num_svg)
        cols.append(
            f'<text x="{cx}" y="74" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" '
            f'font-size="11" letter-spacing="1.2" fill="#8b949e">{label}</text>'
        )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 96" width="100%">
  <rect x="1" y="1" width="838" height="94" rx="12" fill="#0d1117" stroke="#21262d" stroke-width="1.5"/>
  {"".join(cols)}
</svg>'''


def generate_projects_header_svg() -> str:
    hdr_svg, w = render_pixel_text("> PROJECTS", 4, 10, scale=2.4, fill="#3fb950", spacing=1)
    line_x = 18 + w
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 36" width="100%">
  {hdr_svg}
  <line x1="{line_x:.1f}" y1="19" x2="836" y2="19" stroke="#21262d" stroke-width="1.5" stroke-dasharray="5,5"/>
</svg>'''


def generate_project_card_svg(title: str, desc1: str, desc2: str, metric: str, lang: str, seed: int) -> str:
    # Deterministic 5x5 symmetric pixel identicon
    identicon = []
    for r in range(5):
        for c in range(3):
            bit = ((seed * 31 + r * 7 + c * 13) % 11) > 4
            if bit:
                px = 34 + c * 10
                px_m = 34 + (4 - c) * 10
                py = 36 + r * 10
                col = "#3b82f6" if (r + c) % 2 == 0 else "#2563eb"
                identicon.append(f'<rect x="{px}" y="{py}" width="9" height="9" fill="{col}"/>')
                if c != 2:
                    identicon.append(f'<rect x="{px_m}" y="{py}" width="9" height="9" fill="{col}"/>')

    # Pixel star + metric
    star_path = "M120,121h2v2h4v2h-2v2h1v3h-2v-1h-2v1h-2v-3h1v-2h-2v-2h4z"
    metric_svg, _ = render_pixel_text(metric, 134, 119, scale=1.8, fill="#3fb950", spacing=1)

    lang_badges = {
        "TypeScript": ("#3178c6", "TS"),
        "Rust": ("#dea584", "RS"),
        "Python": ("#3776ab", "PY"),
        "JavaScript": ("#f7df1e", "JS"),
    }
    badge_bg, badge_txt = lang_badges.get(lang, ("#3fb950", lang[:2].upper()))
    badge_fg = "#0d1117" if lang in ("Rust", "JavaScript") else "#ffffff"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 412 152" width="100%">
  <rect x="1" y="1" width="410" height="150" rx="12" fill="#0d1117" stroke="#21262d" stroke-width="1.5"/>
  <rect x="20" y="22" width="78" height="78" rx="10" fill="#111d2e"/>
  {"".join(identicon)}
  <text x="116" y="42" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="16" font-weight="700" fill="#f0f6fc">{escape(title)}</text>
  <text x="116" y="66" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="12.5" fill="#8b949e">{escape(desc1)}</text>
  <text x="116" y="84" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="12.5" fill="#8b949e">{escape(desc2)}</text>

  <path d="{star_path}" fill="#3fb950"/>
  {metric_svg}

  <rect x="288" y="118" width="18" height="15" rx="2" fill="{badge_bg}"/>
  <text x="297" y="129" text-anchor="middle" font-family="ui-monospace, monospace" font-size="9" font-weight="700" fill="{badge_fg}">{badge_txt}</text>
  <text x="313" y="130" font-family="ui-monospace, SFMono-Regular, monospace" font-size="12" fill="#8b949e">{escape(lang)}</text>
</svg>'''


def generate_activity_svg(data: dict) -> str:
    hdr_svg, _ = render_pixel_text("> ACTIVITY", 32, 28, scale=2.2, fill="#3fb950", spacing=1)

    # Full 53-week (371 days) heatmap
    total_cells = 53 * 7
    recent_days = data["days"][-total_cells:]
    if len(recent_days) < total_cells:
        recent_days = [("2026-01-01", "0")] * (total_cells - len(recent_days)) + recent_days

    level_colors = {
        "0": "#161b22",
        "1": "#0e4429",
        "2": "#006d32",
        "3": "#26a641",
        "4": "#39d353",
    }
    cells = []
    for idx, (_, lvl) in enumerate(recent_days):
        col = idx // 7
        row = idx % 7
        cx = 32 + col * 14.65
        cy = 68 + row * 15
        fill = level_colors.get(str(lvl), "#161b22")
        cells.append(f'<rect x="{cx:.1f}" y="{cy}" width="11.5" height="11.5" rx="2.5" fill="{fill}"/>')

    summary_txt = f"CURRENT: {data['current_streak']}d  ·  BEST: {data['best_streak']}d  ·  THIS YEAR: {data['commits_year']:,}"
    legend_rects = []
    for li, col_hex in enumerate(["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]):
        legend_rects.append(f'<rect x="{704 + li * 15}" y="186" width="11" height="11" rx="2" fill="{col_hex}"/>')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 216" width="100%">
  <rect x="1" y="1" width="838" height="214" rx="12" fill="#0d1117" stroke="#21262d" stroke-width="1.5"/>
  {hdr_svg}
  <text x="808" y="42" text-anchor="end" font-family="ui-monospace, SFMono-Regular, monospace" font-size="11.5" fill="#8b949e">{escape(summary_txt)}</text>
  {"".join(cells)}
  <text x="696" y="195" text-anchor="end" font-family="ui-monospace, SFMono-Regular, monospace" font-size="10" fill="#8b949e">Less</text>
  {"".join(legend_rects)}
  <text x="783" y="195" font-family="ui-monospace, SFMono-Regular, monospace" font-size="10" fill="#8b949e">More</text>
</svg>'''


def generate_stack_svg() -> str:
    hdr_svg, _ = render_pixel_text("> TECH STACK", 32, 26, scale=2.2, fill="#3fb950", spacing=1)
    rows = [
        ("LANGUAGES", [("TypeScript", "#3178c6"), ("Rust", "#dea584"), ("Python", "#3776ab"), ("JavaScript", "#f7df1e"), ("C", "#5c9ce6")]),
        ("FRAMEWORKS", [("Next.js 15", "#f0f6fc"), ("React", "#61dafb"), ("Tailwind", "#38bdf8"), ("Node.js", "#3fb950"), ("PostgreSQL", "#589be0")]),
        ("TOOLCHAIN", [("Docker", "#0db7ed"), ("AWS", "#ff9900"), ("Git", "#f05032"), ("Vercel", "#f0f6fc"), ("Figma", "#f24e1e")]),
    ]
    elements = []
    ry = 76
    for label, items in rows:
        elements.append(
            f'<text x="32" y="{ry + 16}" font-family="ui-monospace, SFMono-Regular, monospace" font-size="10.5" letter-spacing="1" fill="#8b949e">{label}</text>'
        )
        px = 148
        for name, dot_col in items:
            pw = len(name) * 7.5 + 32
            elements.append(f'<rect x="{px}" y="{ry}" width="{pw:.0f}" height="24" rx="6" fill="#161b22" stroke="#30363d" stroke-width="1"/>')
            elements.append(f'<circle cx="{px + 13}" cy="{ry + 12}" r="3.5" fill="{dot_col}"/>')
            elements.append(
                f'<text x="{px + 23}" y="{ry + 16}" font-family="ui-monospace, SFMono-Regular, monospace" font-size="11.5" fill="#e6edf3">{escape(name)}</text>'
            )
            px += pw + 10
        ry += 38

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 202" width="100%">
  <rect x="1" y="1" width="838" height="200" rx="12" fill="#0d1117" stroke="#21262d" stroke-width="1.5"/>
  {hdr_svg}
  {"".join(elements)}
</svg>'''


def generate_highlights_svg() -> str:
    hdr_svg, _ = render_pixel_text("> HIGHLIGHTS", 32, 26, scale=2.2, fill="#3fb950", spacing=1)
    cards = [
        ("2ND PLACE · HOSTEL HACKATHON", "CampusConnect — Next.js 15, Rust Vectors & Gemini RAG (150+ participants)"),
        ("3RD PLACE · WEB DEV COMPETITION", "Novuria — Luxury ethnic wear e-commerce & automated invoicing (180+ participants)"),
        ("LEAD DEV · DHAROHAR FEST", "Quantum University's annual fest platform handling 2,000+ concurrent users"),
        ("CURRENTLY EXPLORING", "Systems programming in Rust, JavaScript engines (sylva-js-engine) & Machine Learning"),
    ]
    items = []
    cy = 72
    for title, desc in cards:
        items.append(f'<rect x="32" y="{cy}" width="4" height="30" rx="2" fill="#3fb950"/>')
        items.append(
            f'<text x="46" y="{cy + 11}" font-family="ui-monospace, SFMono-Regular, monospace" font-size="11" font-weight="700" letter-spacing="0.8" fill="#f0f6fc">{escape(title)}</text>'
        )
        items.append(
            f'<text x="46" y="{cy + 27}" font-family="-apple-system, BlinkMacSystemFont, \'Segoe UI\', Helvetica, Arial, sans-serif" font-size="12.5" fill="#8b949e">{escape(desc)}</text>'
        )
        cy += 44

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 258" width="100%">
  <rect x="1" y="1" width="838" height="256" rx="12" fill="#0d1117" stroke="#21262d" stroke-width="1.5"/>
  {hdr_svg}
  {"".join(items)}
</svg>'''


def generate_lines_svg(data: dict) -> str:
    hdr_svg, _ = render_pixel_text("> CODE VELOCITY", 32, 26, scale=2.2, fill="#3fb950", spacing=1)
    total_add = data["total_add_7d"]
    total_del = data["total_del_7d"]

    add_svg, _ = render_pixel_text(f"+{total_add}", 32, 74, scale=2.8, fill="#3fb950", spacing=1)
    del_svg, _ = render_pixel_text(f"-{total_del}", 32, 134, scale=2.8, fill="#f85149", spacing=1)

    max_val = max([1] + [max(a, d) for _, a, d in data["daily_lines"]])
    bars = []
    base_y = 166
    max_h = 84
    for i, (lbl, a, d) in enumerate(data["daily_lines"]):
        bx = 376 + i * 62
        ah = max(3 if a > 0 else 2, int(round((a / max_val) * max_h)))
        dh = max(3 if d > 0 else 2, int(round((d / max_val) * max_h)))
        a_col = "#3fb950" if a > 0 else "#161b22"
        d_col = "#f85149" if d > 0 else "#161b22"
        bars.append(f'<rect x="{bx}" y="{base_y - ah}" width="16" height="{ah}" rx="3" fill="{a_col}"/>')
        bars.append(f'<rect x="{bx + 20}" y="{base_y - dh}" width="16" height="{dh}" rx="3" fill="{d_col}"/>')
        bars.append(
            f'<text x="{bx + 18}" y="186" text-anchor="middle" font-family="ui-monospace, SFMono-Regular, monospace" font-size="10.5" fill="#8b949e">{lbl}</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 212" width="100%">
  <rect x="1" y="1" width="838" height="210" rx="12" fill="#0d1117" stroke="#21262d" stroke-width="1.5"/>
  {hdr_svg}
  <text x="808" y="40" text-anchor="end" font-family="ui-monospace, SFMono-Regular, monospace" font-size="11" letter-spacing="0.8" fill="#8b949e">LAST 7 DAYS</text>
  {add_svg}
  <text x="32" y="112" font-family="ui-monospace, SFMono-Regular, monospace" font-size="10.5" letter-spacing="1" fill="#8b949e">LINES WRITTEN</text>
  {del_svg}
  <text x="32" y="172" font-family="ui-monospace, SFMono-Regular, monospace" font-size="10.5" letter-spacing="1" fill="#8b949e">LINES DELETED</text>
  <line x1="364" y1="166" x2="808" y2="166" stroke="#21262d" stroke-width="1"/>
  {"".join(bars)}
</svg>'''


def main() -> None:
    os.makedirs(ASSETS_DIR, exist_ok=True)
    data = fetch_github_data()
    weather = fetch_weather()

    repos_map = data["repos_map"]
    projects = [
        (
            "campus-connect",
            "The Operating System for Student Life.",
            "Next.js 15, Rust Vectors, Gemini RAG.",
            str(max(1, repos_map.get("SakhaSahayak", {}).get("stargazers_count", 1))),
            "TypeScript",
            17,
        ),
        (
            "novuria-revamp",
            "Digital-first luxury ethnic wear",
            "e-commerce platform with invoicing.",
            str(max(1, repos_map.get("novuria-revamp", {}).get("stargazers_count", 1))),
            "TypeScript",
            42,
        ),
        (
            "sylva-js-engine",
            "Custom JavaScript engine & runtime",
            "built from scratch in Rust.",
            str(max(1, repos_map.get("sylva-js-engine", {}).get("stargazers_count", 1))),
            "Rust",
            73,
        ),
        (
            "Project-Sasha",
            "High-performance systems & AI",
            "engineering built in Rust.",
            str(max(1, repos_map.get("Project-Sasha", {}).get("stargazers_count", 1))),
            "Rust",
            99,
        ),
    ]

    files = {
        "header.svg": generate_header_svg(data, weather),
        "about.svg": generate_about_svg(data),
        "stats.svg": generate_stats_svg(data),
        "projects-header.svg": generate_projects_header_svg(),
        "stack.svg": generate_stack_svg(),
        "highlights.svg": generate_highlights_svg(),
        "lines.svg": generate_lines_svg(data),
        "activity.svg": generate_activity_svg(data),
    }
    for idx, (title, d1, d2, metric, lang, seed) in enumerate(projects, start=1):
        files[f"project-{idx}.svg"] = generate_project_card_svg(title, d1, d2, metric, lang, seed)

    for fname, content in files.items():
        with open(os.path.join(ASSETS_DIR, fname), "w", encoding="utf-8") as f:
            f.write(content)

    print(f"Generated {len(files)} Pixel Studio SVGs in {ASSETS_DIR}")


if __name__ == "__main__":
    main()

