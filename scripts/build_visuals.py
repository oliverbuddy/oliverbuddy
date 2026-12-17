#!/usr/bin/env python3
"""生成主页的视觉资产：封面、数据卡与技术栈贴纸。

设计 token（配色、字体、圆角）集中在本文件顶部；改主题只改 token，
再运行 `python3 scripts/build_visuals.py` 重新产出 assets/ 下的 SVG。
封面与数据卡里的动态值（项目名、语言、日期、数字）由 sync_profile.py 回填。
"""
from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
PILLS_DIR = ASSETS / "pills"

SANS = (
    "'PingFang SC', 'Hiragino Sans GB', 'Noto Sans CJK SC', 'Microsoft YaHei', "
    "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Helvetica Neue', Arial, sans-serif"
)
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"

# fmt: off
PALETTES = {
    "light": {
        "mat": "#F3EEE2", "mat_stroke": "#E3DAC8", "dot": "#D8CEBA",
        "card": "#FFFDF8", "card_stroke": "#E9DFCC",
        "ink": "#23211C", "body": "#4B453C", "muted": "#8A8173",
        "accent": "#0A6CFF", "soft": "#E1EEFF", "soft_ink": "#0A5BD6",
        "tape": "#BBD7FF", "tape_op": ".92", "stripe": "#FFFFFF", "stripe_op": ".55",
        "sticky": "#FFEFA6", "sticky_stroke": "#EDD87F", "sticky_ink": "#463809",
        "sticky_muted": "#6F5A1B", "sticky_box": "#B79A3F",
        "icon_bg": "#1E1D1B", "icon_stroke": "#1E1D1B",
        "shadow": "#4A3A1C", "shadow_op": ".22",
        "status": "#2E9E57", "hilite_op": ".20", "stamp_op": ".62",
        "chips": {
            "amber": ("#FCEBC6", "#8A5A0B", "#F0D8A2", "#D99414"),
            "blue": ("#E0EDFF", "#1556B0", "#BDD5F7", "#2F7BF6"),
            "green": ("#DDF2E2", "#1D6B3F", "#B5E0C1", "#2E9E57"),
            "purple": ("#EAE3FC", "#5536B3", "#CFC0F2", "#7B5CF0"),
        },
    },
    "dark": {
        "mat": "#171614", "mat_stroke": "#2B2824", "dot": "#2A2723",
        "card": "#211F1C", "card_stroke": "#38342D",
        "ink": "#F3EFE6", "body": "#C5BEB2", "muted": "#978E80",
        "accent": "#7DB2FF", "soft": "#1C3354", "soft_ink": "#A6CCFF",
        "tape": "#2E4C76", "tape_op": ".92", "stripe": "#9CC2FF", "stripe_op": ".28",
        "sticky": "#FFEFA6", "sticky_stroke": "#D9C264", "sticky_ink": "#463809",
        "sticky_muted": "#6F5A1B", "sticky_box": "#B79A3F",
        "icon_bg": "#302C27", "icon_stroke": "#4C453B",
        "shadow": "#000000", "shadow_op": ".55",
        "status": "#4CC27A", "hilite_op": ".26", "stamp_op": ".68",
        "chips": {
            "amber": ("#3A2E18", "#F4CE86", "#584424", "#E3B15B"),
            "blue": ("#162B45", "#9AC8FF", "#27486F", "#6AA5F5"),
            "green": ("#16301F", "#93D9AA", "#28503A", "#57C07F"),
            "purple": ("#2A2145", "#C3ACFF", "#463A6E", "#9F86F2"),
        },
    },
}

PILLS = [
    ("flutter", "Flutter", "#E3F0FF", "#1B56A8", "#BCD6F8", "#2F80ED"),
    ("dart", "Dart", "#DDF4F0", "#0D665C", "#B3E2D9", "#14B8A6"),
    ("android", "Android", "#DFF4E1", "#1D6B32", "#B7E2BD", "#3DDC84"),
    ("cpp", "C++", "#E7E9FF", "#2F46A8", "#C6CCF8", "#4C5FD7"),
    ("javascript", "JavaScript", "#FDF0C8", "#775800", "#F1DB96", "#E0A800"),
    ("python", "Python", "#E3F2DC", "#28632B", "#C0E2B7", "#3C8C40"),
    ("git", "Git", "#FDE7DC", "#96411C", "#F6C9B3", "#F05033"),
    ("github-actions", "GitHub Actions", "#E6EDF5", "#264B6B", "#C4D5E6", "#2F81F7"),
    ("docker", "Docker", "#DDEDFB", "#165D8C", "#B3D6F0", "#2496ED"),
    ("kubernetes", "Kubernetes", "#EAE3FB", "#4E36A8", "#CDBFEF", "#326CE5"),
]
# fmt: on


# --------------------------------------------------------------------------- #
# 排版度量（近似，留了一点余量，跨系统不挤字）
# --------------------------------------------------------------------------- #
def text_width(text: str, size: float) -> float:
    narrow = set("iljtfI.,:;!'|() ")
    total = 0.0
    for ch in text:
        if ord(ch) > 0x2E80:
            total += size
        elif ch in narrow:
            total += size * 0.36
        elif ch.isupper():
            total += size * 0.68
        elif ch == "#":
            total += size * 0.72
        elif ch in "+":
            total += size * 0.78
        elif ch == " ":
            total += size * 0.30
        else:
            total += size * 0.56
    return total


def svg_doc(width: int, height: int, title: str, body: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" fill="none" role="img" aria-labelledby="t">\n'
        f'  <title id="t">{escape(title)}</title>\n{body}\n</svg>\n'
    )


# --------------------------------------------------------------------------- #
# 元件
# --------------------------------------------------------------------------- #
def chip(t: str, x: float, y: float, label: str, kind: str, h: float = 27, fs: float = 12.3) -> tuple[str, float]:
    p = PALETTES[t]
    bg, fg, bd, dot = p["chips"][kind]
    tw = text_width(label, fs)
    w = round(19 + tw + 10)
    cy = y + h / 2
    rx = 8 if h >= 26 else 7
    out = (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{bg}" stroke="{bd}"/>'
        f'<circle cx="{x + 12}" cy="{cy:.1f}" r="{2.6 if h >= 26 else 2.4}" fill="{dot}"/>'
        f'<text x="{x + 19}" y="{cy + fs * 0.35:.1f}" font-family="{SANS}" font-size="{fs}" '
        f'font-weight="600" fill="{fg}">{escape(label)}</text>'
    )
    return out, w


def chip_row(t: str, x: float, y: float, items: list[tuple[str, str]], h: float = 27, fs: float = 12.3, gap: float = 9) -> str:
    out = []
    cursor = x
    for label, kind in items:
        svg, w = chip(t, cursor, y, label, kind, h, fs)
        out.append(svg)
        cursor += w + gap
    return "".join(out)


def tape(t: str, x: float, y: float, w: float, h: float, angle: float) -> str:
    p = PALETTES[t]
    cx, cy = x + w / 2, y + h / 2
    return (
        f'<g transform="rotate({angle} {cx} {cy})">'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="3" fill="{p["tape"]}" fill-opacity="{p["tape_op"]}"/>'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="3" fill="url(#stripes)"/>'
        f"</g>"
    )


def tool_icon(t: str, tx: float, ty: float, scale: float, angle: float) -> str:
    p = PALETTES[t]
    return f'''<g transform="translate({tx} {ty}) rotate({angle}) scale({scale})">
    <rect x="0" y="0" width="96" height="96" rx="23" fill="{p["icon_bg"]}" stroke="{p["icon_stroke"]}" filter="url(#tileShadow)"/>
    <rect x="24" y="19" width="45" height="58" rx="7" fill="#F7F4ED"/>
    <rect x="33" y="31" width="25" height="3.4" rx="1.7" fill="#26241F"/>
    <rect x="33" y="42" width="17" height="3.4" rx="1.7" fill="#26241F"/>
    <rect x="33" y="55" width="25" height="4" rx="2" fill="#0A6CFF"/>
    <g transform="rotate(38 62 44)">
      <rect x="57" y="8" width="11" height="46" rx="5.5" fill="#F4F1EA" stroke="#1F1D1A" stroke-width="2.2"/>
      <path d="M56.5 54 L68.5 54 L62.5 73 Z" fill="#F4F1EA" stroke="#1F1D1A" stroke-width="2.2" stroke-linejoin="round"/>
      <path d="M60.3 67.5 L64.7 67.5 L62.5 73 Z" fill="#0A6CFF"/>
    </g>
  </g>'''


def sticky_note(t: str, tx: float, ty: float, w: float, h: float, angle: float, mobile: bool) -> str:
    p = PALETTES[t]
    if mobile:
        title_fs, row_fs, box, row_x, text_x, rows, title_y = 11.8, 12.0, 14, 14, 35, (38, 62, 86), 26
        pad_top = 0
    else:
        title_fs, row_fs, box, row_x, text_x, rows, title_y = 13.0, 14.0, 17, 18, 44, (46, 75, 104), 33
    rows_svg = []
    items = [("界面：写完了", True), ("服务端：也通了", True), ("明天继续写", False)]
    for (label, done), ry in zip(items, rows):
        r = 4.5 if not mobile else 3.8
        box_svg = (
            f'<rect x="{row_x}" y="{ry}" width="{box}" height="{box}" rx="{r}" fill="#0A6CFF"/>'
            f'<path d="M{row_x + box * 0.24:.1f} {ry + box * 0.52:.1f} l{box * 0.2:.1f} {box * 0.2:.1f} l{box * 0.36:.1f} -{box * 0.4:.1f}" '
            f'stroke="#FFFFFF" stroke-width="{2.3 if not mobile else 2}" stroke-linecap="round" stroke-linejoin="round"/>'
            if done
            else f'<rect x="{row_x + 1}" y="{ry + 1}" width="{box - 2}" height="{box - 2}" rx="{r - 1}" fill="none" stroke="{p["sticky_box"]}" stroke-width="1.8"/>'
        )
        color = p["sticky_ink"] if done else p["sticky_muted"]
        rows_svg.append(
            box_svg
            + f'<text x="{text_x}" y="{ry + box - (box - row_fs) / 2 - 1:.1f}" font-family="{SANS}" '
            f'font-size="{row_fs}" font-weight="{"600" if done else "500"}" fill="{color}">{escape(label)}</text>'
        )
    return f'''<g transform="translate({tx} {ty}) rotate({angle})">
    <rect x="0" y="0" width="{w}" height="{h}" rx="5" fill="{p["sticky"]}" stroke="{p["sticky_stroke"]}" filter="url(#stickyShadow)"/>
    <text x="{row_x + 2}" y="{title_y}" font-family="{SANS}" font-size="{title_fs}" font-weight="700" fill="{p["sticky_ink"]}">今天的待办</text>
    {''.join(rows_svg)}
  </g>'''


def stamp(t: str, cx: float, cy: float, r: float, size: str) -> str:
    p = PALETTES[t]
    accent = p["accent"]
    op = p["stamp_op"]
    inner = r * 0.86
    if size == "desktop":
        fs_top, fs_mid, fs_bot = 9.0, 23.0, 9.5
        y_top, y_mid, y_bot = -r * 0.32, r * 0.14, r * 0.48
    else:
        fs_top, fs_mid, fs_bot = 7.6, 18.5, 8.0
        y_top, y_mid, y_bot = -r * 0.30, r * 0.15, r * 0.50
    return f'''<g transform="translate({cx} {cy}) rotate(-10)" opacity="{op}">
    <circle r="{r}" stroke="{accent}" stroke-width="{2.4 if size == 'desktop' else 2.0}"/>
    <circle r="{inner:.1f}" stroke="{accent}" stroke-width="1.3" stroke-dasharray="3 3.2" opacity=".8"/>
    <g font-family="{MONO}" text-anchor="middle" fill="{accent}">
      <text y="{y_top:.1f}" font-size="{fs_top}" letter-spacing="2.6" font-weight="600">EST.</text>
      <text y="{y_mid:.1f}" font-family="{SANS}" font-size="{fs_mid}" font-weight="700" letter-spacing="1.2"><tspan id="v-since">2015</tspan></text>
      <text y="{y_bot:.1f}" font-family="{SANS}" font-size="{fs_bot}" letter-spacing="1.6" font-weight="600">仍在写代码</text>
    </g>
  </g>'''


# --------------------------------------------------------------------------- #
# 封面
# --------------------------------------------------------------------------- #
def cover_defs(t: str) -> str:
    p = PALETTES[t]
    return f'''  <defs>
    <pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1.25" fill="{p["dot"]}"/>
    </pattern>
    <pattern id="stripes" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
      <rect width="2.4" height="7" fill="{p["stripe"]}" fill-opacity="{p["stripe_op"]}"/>
    </pattern>
    <filter id="cardShadow" x="-12%" y="-15%" width="124%" height="140%">
      <feDropShadow dx="0" dy="13" stdDeviation="16" flood-color="{p["shadow"]}" flood-opacity="{p["shadow_op"]}"/>
    </filter>
    <filter id="stickyShadow" x="-15%" y="-15%" width="130%" height="150%">
      <feDropShadow dx="0" dy="9" stdDeviation="11" flood-color="{p["shadow"]}" flood-opacity="{p["shadow_op"]}"/>
    </filter>
    <filter id="tileShadow" x="-25%" y="-25%" width="150%" height="160%">
      <feDropShadow dx="0" dy="8" stdDeviation="9" flood-color="{p["shadow"]}" flood-opacity="{p["shadow_op"]}"/>
    </filter>
    <filter id="softText" x="-5%" y="-5%" width="110%" height="110%">
      <feDropShadow dx="0" dy="1" stdDeviation="1.2" flood-color="{p["shadow"]}" flood-opacity="0"/>
    </filter>
  </defs>'''


def cover_desktop(t: str) -> str:
    p = PALETTES[t]
    w, h = 1012, 512
    strips = f'<rect x="2" y="2" width="1008" height="508" rx="26" fill="{p["mat"]}" stroke="{p["mat_stroke"]}" stroke-width="1.5"/><rect x="2" y="2" width="1008" height="508" rx="26" fill="url(#dots)"/>'
    card = f'''<g transform="rotate(-1.3 348 258)">
    <rect x="46" y="64" width="628" height="398" rx="18" fill="{p["card"]}" stroke="{p["card_stroke"]}" filter="url(#cardShadow)"/>
    {tape(t, 164, 49, 132, 30, -3)}
    <rect x="84" y="88" width="96" height="24" rx="7" fill="{p["soft"]}"/>
    <text x="132" y="104.6" text-anchor="middle" font-family="{SANS}" font-size="11.5" font-weight="600" fill="{p["soft_ink"]}">小记 · 公开版</text>
    <text x="636" y="104.2" text-anchor="end" font-family="{MONO}" font-size="11" fill="{p["muted"]}"><tspan fill="{p["status"]}" font-size="8.5">●</tspan> <tspan id="v-today">2026.12.17 周四</tspan> · 已保存</text>
    <text x="84" y="172" font-family="{SANS}" font-size="50" font-weight="700" letter-spacing="-.5" fill="{p["ink"]}">写了十年，</text>
    <rect x="79" y="202" width="402" height="24" rx="5" fill="{p["accent"]}" fill-opacity="{p["hilite_op"]}"/>
    <text x="84" y="224" font-family="{SANS}" font-size="50" font-weight="700" letter-spacing="-.5" fill="{p["ink"]}">从界面到服务端。</text>
    <g font-family="{SANS}" font-size="15.5" fill="{p["body"]}">
      <text x="84" y="279">你好，我是 Oliver —— 一名写了十年软件的工程师。</text>
      <text x="84" y="304">现在独立做「小记」：Flutter / Dart 写手机应用，也写服务端、</text>
      <text x="84" y="329">脚本和让它们自己跑起来的自动化工具。</text>
    </g>
    {chip_row(t, 84, 349, [("十年", "amber"), ("Flutter", "blue"), ("本地优先", "green"), ("独立开发", "purple")])}
    <line x1="84" y1="395" x2="636" y2="395" stroke="{p["card_stroke"]}" stroke-width="1.2"/>
    <g font-family="{SANS}">
      <text x="84" y="417" font-size="10.5" letter-spacing=".6" fill="{p["muted"]}">现在在做</text>
      <text x="292" y="417" font-size="10.5" letter-spacing=".6" fill="{p["muted"]}">主力语言</text>
      <text x="480" y="417" font-size="10.5" letter-spacing=".6" fill="{p["muted"]}">最近更新</text>
      <text id="v-building" x="84" y="440" font-size="14" font-weight="700" fill="{p["ink"]}">private_notes</text>
      <text id="v-stack" x="292" y="440" font-size="14" font-weight="700" fill="{p["ink"]}">DART</text>
      <text id="v-updated" x="480" y="440" font-size="14" font-weight="700" fill="{p["ink"]}">2026.12.14</text>
    </g>
  </g>'''
    decor = f'''{tool_icon(t, 782, 54, 1, 5)}
  <g transform="rotate(4 851 180)">
    <rect x="804" y="166" width="94" height="28" rx="9" fill="{p["chips"]["amber"][0]}" stroke="{p["chips"]["amber"][2]}"/>
    <text x="851" y="185" text-anchor="middle" font-family="{SANS}" font-size="12.3" font-weight="600" fill="{p["chips"]["amber"][1]}">小记 · 作者</text>
  </g>
  {sticky_note(t, 702, 204, 246, 148, 3.2, False)}
  {stamp(t, 884, 414, 50, "desktop")}'''
    body = cover_defs(t) + "\n  " + strips + "\n  " + card + "\n  " + decor
    return svg_doc(w, h, "OLIVERBUDDY · 写了十年，从界面到服务端。", body)


def cover_mobile(t: str) -> str:
    p = PALETTES[t]
    w, h = 390, 580
    strips = f'<rect x="2" y="2" width="386" height="576" rx="24" fill="{p["mat"]}" stroke="{p["mat_stroke"]}" stroke-width="1.4"/><rect x="2" y="2" width="386" height="576" rx="24" fill="url(#dots)"/>'
    card = f'''<g transform="rotate(-.9 195 245)">
    <rect x="18" y="58" width="354" height="372" rx="16" fill="{p["card"]}" stroke="{p["card_stroke"]}" filter="url(#cardShadow)"/>
    {tape(t, 62, 43, 96, 23, -3)}
    <rect x="40" y="82" width="86" height="21" rx="6" fill="{p["soft"]}"/>
    <text x="83" y="96.6" text-anchor="middle" font-family="{SANS}" font-size="10.2" font-weight="600" fill="{p["soft_ink"]}">小记 · 公开版</text>
    <text x="350" y="97.2" text-anchor="end" font-family="{MONO}" font-size="9.4" fill="{p["muted"]}"><tspan fill="{p["status"]}" font-size="7.6">●</tspan> <tspan id="v-today">2026.12.17 周四</tspan> · 已保存</text>
    <text x="40" y="150" font-family="{SANS}" font-size="33" font-weight="700" letter-spacing="-.4" fill="{p["ink"]}">写了十年，</text>
    <rect x="37" y="172" width="284" height="18" rx="4" fill="{p["accent"]}" fill-opacity="{p["hilite_op"]}"/>
    <text x="40" y="188" font-family="{SANS}" font-size="33" font-weight="700" letter-spacing="-.4" fill="{p["ink"]}">从界面到服务端。</text>
    <g font-family="{SANS}" font-size="12.6" fill="{p["body"]}">
      <text x="40" y="222">你好，我是 Oliver，一名写了十年软件的工程师。</text>
      <text x="40" y="242">现在独立做「小记」：用 Flutter 和 Dart 写手机</text>
      <text x="40" y="262">应用；也写服务端、脚本和自动化工具。</text>
    </g>
    {chip_row(t, 40, 281, [("十年", "amber"), ("Flutter", "blue"), ("本地优先", "green")], h=25, fs=11.2, gap=8)}
    <line x1="40" y1="324" x2="350" y2="324" stroke="{p["card_stroke"]}" stroke-width="1.1"/>
    <g font-family="{SANS}">
      <text x="40" y="344" font-size="9.4" letter-spacing=".5" fill="{p["muted"]}">现在在做</text>
      <text x="150" y="344" font-size="9.4" letter-spacing=".5" fill="{p["muted"]}">主力语言</text>
      <text x="250" y="344" font-size="9.4" letter-spacing=".5" fill="{p["muted"]}">最近更新</text>
      <text id="v-building" x="40" y="363" font-size="11.8" font-weight="700" fill="{p["ink"]}">private_notes</text>
      <text id="v-stack" x="150" y="363" font-size="11.8" font-weight="700" fill="{p["ink"]}">DART</text>
      <text id="v-updated" x="250" y="363" font-size="11.8" font-weight="700" fill="{p["ink"]}">2026.12.14</text>
    </g>
  </g>'''
    decor = f'''{tool_icon(t, 320, 96, 0.66, 7)}
  {sticky_note(t, 198, 404, 176, 118, 2.8, True)}
  {stamp(t, 78, 512, 42, "mobile")}'''
    body = cover_defs(t) + "\n  " + strips + "\n  " + card + "\n  " + decor
    return svg_doc(w, h, "OLIVERBUDDY · 写了十年，从界面到服务端。", body)


# --------------------------------------------------------------------------- #
# 数据卡
# --------------------------------------------------------------------------- #
STATS_META = [
    ("s-repos", "公开仓库", "01", "blue"),
    ("s-followers", "关注者", "07", "green"),
    ("s-stars", "累计 Star", "00", "amber"),
    ("s-updated", "最近更新", "2026.12.14", "purple"),
]


def stats_slab(t: str, w: int, h: int, rx: int) -> str:
    p = PALETTES[t]
    return (
        f'<defs><pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1.25" fill="{p["dot"]}"/></pattern></defs>'
        f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="{rx}" fill="{p["mat"]}" stroke="{p["mat_stroke"]}" stroke-width="1.5"/>'
        f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="{rx}" fill="url(#dots)"/>'
    )


def stats_desktop(t: str) -> str:
    p = PALETTES[t]
    w, h = 1012, 156
    cells = []
    xs = [40, 277, 514, 751]
    for (sid, label, value, kind), x in zip(STATS_META, xs):
        bg, fg, bd, dot = p["chips"][kind]
        big = 40 if sid != "s-updated" else 28
        baseline = 102 if sid != "s-updated" else 99
        cells.append(
            f'<circle cx="{x + 3}" cy="44" r="3.4" fill="{dot}"/>'
            f'<text x="{x + 13}" y="48" font-family="{SANS}" font-size="11.5" letter-spacing=".8" fill="{p["muted"]}">{label}</text>'
            f'<text id="{sid}" x="{x}" y="{baseline}" font-family="{SANS}" font-size="{big}" font-weight="700" letter-spacing="{-.6 if big == 40 else 0}" fill="{p["ink"]}">{value}</text>'
        )
    seps = "".join(
        f'<line x1="{sx}" y1="32" x2="{sx}" y2="122" stroke="{p["card_stroke"]}" stroke-width="1.3" stroke-dasharray="3 4"/>'
        for sx in (258.5, 495.5, 732.5)
    )
    body = stats_slab(t, w, h, 22) + seps + "".join(cells)
    return svg_doc(w, h, "GitHub 数据：公开仓库、关注者、累计 Star 与最近更新", body)


def stats_mobile(t: str) -> str:
    p = PALETTES[t]
    w, h = 390, 202
    cells = []
    layout = [(32, 40, "s-repos"), (206, 40, "s-followers"), (32, 124, "s-stars"), (206, 124, "s-updated")]
    for (sid, label, value, kind), (x, label_y, _) in zip(STATS_META, layout):
        bg, fg, bd, dot = p["chips"][kind]
        big = 38 if sid != "s-updated" else 22.5
        val_y = label_y + 39 if sid != "s-updated" else label_y + 36
        cells.append(
            f'<circle cx="{x + 3}" cy="{label_y - 4}" r="3" fill="{dot}"/>'
            f'<text x="{x + 12}" y="{label_y}" font-family="{SANS}" font-size="10.8" letter-spacing=".6" fill="{p["muted"]}">{label}</text>'
            f'<text id="{sid}" x="{x}" y="{val_y}" font-family="{SANS}" font-size="{big}" font-weight="700" letter-spacing="-.4" fill="{p["ink"]}">{value}</text>'
        )
    seps = (
        f'<line x1="195" y1="26" x2="195" y2="170" stroke="{p["card_stroke"]}" stroke-width="1.3" stroke-dasharray="3 4"/>'
        f'<line x1="24" y1="104" x2="366" y2="104" stroke="{p["card_stroke"]}" stroke-width="1.3" stroke-dasharray="3 4"/>'
    )
    body = stats_slab(t, w, h, 20) + seps + "".join(cells)
    return svg_doc(w, h, "GitHub 数据：公开仓库、关注者、累计 Star 与最近更新", body)


# --------------------------------------------------------------------------- #
# 技术栈贴纸
# --------------------------------------------------------------------------- #
def pill_svg(label: str, bg: str, fg: str, bd: str, dot: str) -> str:
    h = 24
    tw = text_width(label, 12)
    w = round(17 + tw + 10)
    return svg_doc(
        w,
        h,
        label,
        f'<rect x=".5" y=".5" width="{w - 1}" height="23" rx="8" fill="{bg}" stroke="{bd}"/>'
        f'<circle cx="10.2" cy="12" r="2.4" fill="{dot}"/>'
        f'<text x="17" y="16" font-family="{SANS}" font-size="12" font-weight="600" fill="{fg}">{escape(label)}</text>',
    )


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    PILLS_DIR.mkdir(parents=True, exist_ok=True)
    outputs: dict[str, str] = {}
    for t in ("light", "dark"):
        outputs[f"assets/cover-desktop-{t}.svg"] = cover_desktop(t)
        outputs[f"assets/cover-mobile-{t}.svg"] = cover_mobile(t)
        outputs[f"assets/stats-desktop-{t}.svg"] = stats_desktop(t)
        outputs[f"assets/stats-mobile-{t}.svg"] = stats_mobile(t)
    for slug, label, bg, fg, bd, dot in PILLS:
        outputs[f"assets/pills/{slug}.svg"] = pill_svg(label, bg, fg, bd, dot)
    for rel, content in outputs.items():
        path = ROOT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    print(f"wrote {len(outputs)} asset(s)")


if __name__ == "__main__":
    main()
