#!/usr/bin/env python3
"""生成主页的整套纸感卡片：封面、关于、技术栈、数据、联系（作品卡由同步脚本生成）。

设计 token（配色、字体、圆角）集中在本文件顶部；改主题只改 token，
再运行 `python3 scripts/build_visuals.py` 重新产出 assets/ 下的 SVG。
封面与数据卡里的动态值、以及作品卡内容，由 sync_profile.py 回填。
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
PILLS_DIR = ASSETS / "pills"
CONFIG = ROOT / "scripts" / "profile_config.json"

SANS = (
    "'PingFang SC', 'Hiragino Sans GB', 'Noto Sans CJK SC', 'Microsoft YaHei', "
    "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Helvetica Neue', Arial, sans-serif"
)
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"
SERIF = (
    "'Songti SC', 'STSong', 'Noto Serif CJK SC', 'Source Han Serif SC', 'SimSun', "
    "'Times New Roman', serif"
)

# fmt: off
PALETTES = {
    "light": {
        "mat": "#F3EEE2", "mat_stroke": "#E3DAC8", "dot": "#D8CEBA",
        "card": "#FFFDF8", "card_stroke": "#E9DFCC", "cell": "#FBF6EC",
        "ink": "#23211C", "body": "#4B453C", "muted": "#8A8173",
        "accent": "#0A6CFF", "soft": "#E1EEFF", "soft_ink": "#0A5BD6",
        "tape": "#BBD7FF", "tape_op": ".92", "stripe": "#FFFFFF", "stripe_op": ".55",
        "sticky": "#FFEFA6", "sticky_stroke": "#EDD87F", "sticky_ink": "#463809",
        "sticky_muted": "#6F5A1B", "sticky_box": "#B79A3F",
        "icon_bg": "#1E1D1B", "icon_stroke": "#1E1D1B",
        "shadow": "#4A3A1C", "shadow_op": ".22",
        "status": "#2E9E57", "hilite_op": ".20", "stamp_op": ".62",
        "seal": "#B63A2C", "seal_ink": "#FFF8EC",
        "sun": "#F1E2BE", "mt_back": "#DCE8F1", "mt_front": "#C4D8E6", "flake": "#9FB7CC",
        "chips": {
            "amber": ("#FCEBC6", "#8A5A0B", "#F0D8A2", "#D99414"),
            "blue": ("#E0EDFF", "#1556B0", "#BDD5F7", "#2F7BF6"),
            "green": ("#DDF2E2", "#1D6B3F", "#B5E0C1", "#2E9E57"),
            "purple": ("#EAE3FC", "#5536B3", "#CFC0F2", "#7B5CF0"),
        },
    },
    "dark": {
        "mat": "#171614", "mat_stroke": "#2B2824", "dot": "#2A2723",
        "card": "#211F1C", "card_stroke": "#38342D", "cell": "#1B1916",
        "ink": "#F3EFE6", "body": "#C5BEB2", "muted": "#978E80",
        "accent": "#7DB2FF", "soft": "#1C3354", "soft_ink": "#A6CCFF",
        "tape": "#2E4C76", "tape_op": ".92", "stripe": "#9CC2FF", "stripe_op": ".28",
        "sticky": "#FFEFA6", "sticky_stroke": "#D9C264", "sticky_ink": "#463809",
        "sticky_muted": "#6F5A1B", "sticky_box": "#B79A3F",
        "icon_bg": "#302C27", "icon_stroke": "#4C453B",
        "shadow": "#000000", "shadow_op": ".55",
        "status": "#4CC27A", "hilite_op": ".26", "stamp_op": ".68",
        "seal": "#CE5F4E", "seal_ink": "#FFF3E2",
        "sun": "#3B3424", "mt_back": "#22303C", "mt_front": "#2D4050", "flake": "#B7CBE0",
        "chips": {
            "amber": ("#3A2E18", "#F4CE86", "#584424", "#E3B15B"),
            "blue": ("#162B45", "#9AC8FF", "#27486F", "#6AA5F5"),
            "green": ("#16301F", "#93D9AA", "#28503A", "#57C07F"),
            "purple": ("#2A2145", "#C3ACFF", "#463A6E", "#9F86F2"),
        },
    },
}
# fmt: on

# 技术贴纸：固定的浅色贴纸风，浅/深背景都成立
PILLS = [
    ("android", "Android", "#DFF4E1", "#1D6B32", "#B7E2BD", "#3DDC84"),
    ("ios", "iOS", "#ECE9E2", "#3A352C", "#DAD3C4", "#6E6658"),
    ("flutter", "Flutter", "#E3F0FF", "#1B56A8", "#BCD6F8", "#2F80ED"),
    ("dart", "Dart", "#DDF4F0", "#0D665C", "#B3E2D9", "#14B8A6"),
    ("kotlin", "Kotlin", "#ECE6FF", "#4A2DA8", "#D5C9FA", "#7F5AF0"),
    ("java", "Java", "#FFE9D6", "#8F4712", "#F4CDAC", "#E07B39"),
    ("python", "Python", "#E3F2DC", "#28632B", "#C0E2B7", "#3C8C40"),
    ("web", "Web 前端", "#DDF3F6", "#0E6270", "#B4E1E8", "#18A5B8"),
    ("javascript", "JavaScript", "#FDF0C8", "#775800", "#F1DB96", "#E0A800"),
    ("git", "Git", "#FDE7DC", "#96411C", "#F6C9B3", "#F05033"),
    ("github-actions", "GitHub Actions", "#E6EDF5", "#264B6B", "#C4D5E6", "#2F81F7"),
    ("docker", "Docker", "#DDEDFB", "#165D8C", "#B3D6F0", "#2496ED"),
]

TOOLKIT_ROWS = [
    ("移动端", ["Android", "iOS", "Flutter", "Dart", "Kotlin"]),
    ("服务端", ["Java", "Python"]),
    ("前端", ["Web 前端", "JavaScript"]),
    ("工程", ["Git", "GitHub Actions", "Docker"]),
]

# fmt: off
PILLS_BY_NAME = {label.lower(): (bg, fg, bd, dot) for _, label, bg, fg, bd, dot in PILLS}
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


def wrap_text(text: str, size: float, max_w: float) -> list[str]:
    """按估算宽度折行；中文逐字断，英文/数字尽量整词保留，句读不落单。"""
    no_start = set("，。、；：！？）」』》】…·%")
    tokens = re.findall(r"[A-Za-z0-9_.\-/+:#%]+|\s+|.", text)
    lines: list[str] = []
    cur = ""
    for token in tokens:
        if token.isspace() and not cur:
            continue
        if cur and token in no_start:
            cur += token
            continue
        candidate = cur + token
        if cur and text_width(candidate, size) > max_w:
            lines.append(cur.rstrip())
            cur = "" if token.isspace() else token
        else:
            cur = candidate
    if cur.strip():
        lines.append(cur.rstrip())
    return lines or [""]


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


def draw_pill(t: str, x: float, y: float, label: str, h: float = 24, fs: float = 12) -> tuple[str, float]:
    """卡内贴纸；未收录的技术退回配色稳妥的浅蓝贴纸。"""
    bg, fg, bd, dot = PILLS_BY_NAME.get(label.lower(), ("#E7EFFA", "#1B4C8A", "#C5D8F2", "#2F7BF6"))
    w = round(17 + text_width(label, fs) + 10)
    cy = y + h / 2
    out = (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{bg}" stroke="{bd}"/>'
        f'<circle cx="{x + 10}" cy="{cy:.1f}" r="2.4" fill="{dot}"/>'
        f'<text x="{x + 17}" y="{cy + fs * 0.35:.1f}" font-family="{SANS}" font-size="{fs}" '
        f'font-weight="600" fill="{fg}">{escape(label)}</text>'
    )
    return out, w


def pills_flow(
    t: str,
    labels: list[str],
    x: float,
    y: float,
    max_x: float,
    h: float = 24,
    fs: float = 12,
    gap: float = 7,
    row_gap: float = 8,
) -> tuple[str, float]:
    """从左到右排贴纸，放不下就换行；返回 (svg, 底部 y)。"""
    out: list[str] = []
    cursor_x = x
    cursor_y = y
    for label in labels:
        w = round(17 + text_width(label, fs) + 10)
        if cursor_x > x and cursor_x + w > max_x:
            cursor_x = x
            cursor_y += h + row_gap
        svg, _ = draw_pill(t, cursor_x, cursor_y, label, h, fs)
        out.append(svg)
        cursor_x += w + gap
    return "".join(out), cursor_y + h


def pill_svg(label: str, bg: str, fg: str, bd: str, dot: str) -> str:
    h = 24
    w = round(17 + text_width(label, 12) + 10)
    return svg_doc(
        w,
        h,
        label,
        f'<rect x=".5" y=".5" width="{w - 1}" height="23" rx="8" fill="{bg}" stroke="{bd}"/>'
        f'<circle cx="10.2" cy="12" r="2.4" fill="{dot}"/>'
        f'<text x="17" y="16" font-family="{SANS}" font-size="12" font-weight="600" fill="{fg}">{escape(label)}</text>',
    )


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
    else:
        title_fs, row_fs, box, row_x, text_x, rows, title_y = 13.0, 14.0, 17, 18, 44, (46, 75, 104), 33
    rows_svg = []
    items = [("Android 端", True), ("WebDAV 备份", False), ("iOS 端", False)]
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
    <text x="{row_x + 2}" y="{title_y}" font-family="{SANS}" font-size="{title_fs}" font-weight="700" fill="{p["sticky_ink"]}">近期计划</text>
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
      <text y="{y_mid:.1f}" font-family="{SANS}" font-size="{fs_mid}" font-weight="700" letter-spacing="1.2"><tspan id="v-since">2013</tspan></text>
      <text y="{y_bot:.1f}" font-family="{SANS}" font-size="{fs_bot}" letter-spacing="1.6" font-weight="600">仍在写代码</text>
    </g>
  </g>'''


# --------------------------------------------------------------------------- #
# 通用卡片外壳
# --------------------------------------------------------------------------- #
def card_defs(t: str, shadow: bool = True) -> str:
    p = PALETTES[t]
    shadow_def = ""
    if shadow:
        shadow_def = f'''
    <filter id="cardShadow" x="-8%" y="-12%" width="116%" height="132%">
      <feDropShadow dx="0" dy="10" stdDeviation="14" flood-color="{p["shadow"]}" flood-opacity="{p["shadow_op"]}"/>
    </filter>'''
    return f'''  <defs>
    <pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1.25" fill="{p["dot"]}"/>
    </pattern>
    <pattern id="stripes" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
      <rect width="2.4" height="7" fill="{p["stripe"]}" fill-opacity="{p["stripe_op"]}"/>
    </pattern>{shadow_def}
  </defs>'''


def mat_frame(t: str, w: int, h: int, rx: int = 26) -> str:
    p = PALETTES[t]
    return (
        f'<rect x="2" y="2" width="{w - 4}" height="{h - 4}" rx="{rx}" fill="{p["mat"]}" stroke="{p["mat_stroke"]}" stroke-width="1.5"/>'
        f'<rect x="2" y="2" width="{w - 4}" height="{h - 4}" rx="{rx}" fill="url(#dots)"/>'
    )


def sheet(t: str, x: float, y: float, w: float, h: float, rx: float = 18) -> str:
    p = PALETTES[t]
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{p["card"]}" '
        f'stroke="{p["card_stroke"]}" filter="url(#cardShadow)"/>'
    )


def kicker(t: str, x: float, y: float, label: str) -> str:
    p = PALETTES[t]
    return (
        f'<text x="{x}" y="{y}" font-family="{MONO}" font-size="10.6" letter-spacing="1.5" '
        f'font-weight="600" fill="{p["muted"]}">{escape(label)}</text>'
    )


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
    <text x="84" y="172" font-family="{SANS}" font-size="50" font-weight="700" letter-spacing="-.5" fill="{p["ink"]}">我写软件，</text>
    <rect x="79" y="202" width="452" height="24" rx="5" fill="{p["accent"]}" fill-opacity="{p["hilite_op"]}"/>
    <text x="84" y="224" font-family="{SANS}" font-size="50" font-weight="700" letter-spacing="-.5" fill="{p["ink"]}">也替人守一页安静。</text>
    <g font-family="{SANS}" font-size="15.5" fill="{p["body"]}">
      <text x="84" y="279">我是 Oliver。爱做安静、耐用、离了网络也能活的小东西。</text>
      <text x="84" y="304">做过应用、组件与服务，如今把偏爱都收进「小记」——</text>
      <text x="84" y="329">一册不登录、不联网的笔记；字落在自己的硬盘上，才算真的写下。</text>
    </g>
    {chip_row(t, 84, 349, [("v13.0", "amber"), ("独立开发", "blue"), ("本地优先", "green"), ("写字的人", "purple")])}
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
    return svg_doc(w, h, "封面：我写软件，也替人守一页安静。我是 Oliver。爱做安静、耐用、离了网络也能活的小东西。做过应用、组件与服务，如今把偏爱都收进小记——一册不登录、不联网的笔记；字落在自己的硬盘上，才算真的写下。", body)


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
    <text x="40" y="150" font-family="{SANS}" font-size="33" font-weight="700" letter-spacing="-.4" fill="{p["ink"]}">我写软件，</text>
    <rect x="37" y="172" width="300" height="18" rx="4" fill="{p["accent"]}" fill-opacity="{p["hilite_op"]}"/>
    <text x="40" y="188" font-family="{SANS}" font-size="33" font-weight="700" letter-spacing="-.4" fill="{p["ink"]}">也替人守一页安静。</text>
    <g font-family="{SANS}" font-size="12.6" fill="{p["body"]}">
      <text x="40" y="212">我是 Oliver。爱做安静、耐用、</text>
      <text x="40" y="232">离网也能活的小东西。如今把偏爱</text>
      <text x="40" y="252">都收进「小记」：一册不登录、不联网</text>
      <text x="40" y="272">的笔记；字落在自己硬盘，才算写下。</text>
    </g>
    {chip_row(t, 40, 286, [("v13.0", "amber"), ("本地优先", "blue"), ("写字的人", "purple")], h=25, fs=11.2, gap=8)}
    <line x1="40" y1="330" x2="350" y2="330" stroke="{p["card_stroke"]}" stroke-width="1.1"/>
    <g font-family="{SANS}">
      <text x="40" y="348" font-size="9.4" letter-spacing=".5" fill="{p["muted"]}">现在在做</text>
      <text x="150" y="348" font-size="9.4" letter-spacing=".5" fill="{p["muted"]}">主力语言</text>
      <text x="250" y="348" font-size="9.4" letter-spacing=".5" fill="{p["muted"]}">最近更新</text>
      <text id="v-building" x="40" y="367" font-size="11.8" font-weight="700" fill="{p["ink"]}">private_notes</text>
      <text id="v-stack" x="150" y="367" font-size="11.8" font-weight="700" fill="{p["ink"]}">DART</text>
      <text id="v-updated" x="250" y="367" font-size="11.8" font-weight="700" fill="{p["ink"]}">2026.12.14</text>
    </g>
  </g>'''
    decor = f'''{tool_icon(t, 320, 96, 0.66, 7)}
  {sticky_note(t, 198, 404, 176, 118, 2.8, True)}
  {stamp(t, 78, 512, 42, "mobile")}'''
    body = cover_defs(t) + "\n  " + strips + "\n  " + card + "\n  " + decor
    return svg_doc(w, h, "封面：我写软件，也替人守一页安静。我是 Oliver。爱做安静、耐用、离了网络也能活的小东西。如今把偏爱都收进小记——一册不登录、不联网的笔记；字落在自己的硬盘上，才算真的写下。", body)


# --------------------------------------------------------------------------- #
# 题记：《沁园春·雪》（毛泽东）
# --------------------------------------------------------------------------- #
POEM_COLS = [
    "北国风光，千里冰封，万里雪飘。",
    "望长城内外，惟余莽莽；",
    "大河上下，顿失滔滔。",
    "山舞银蛇，原驰蜡象，欲与天公试比高。",
    "须晴日，看红装素裹，分外妖娆。",
    "江山如此多娇，引无数英雄竞折腰。",
    "惜秦皇汉武，略输文采；",
    "唐宗宋祖，稍逊风骚。",
    "一代天骄，成吉思汗，只识弯弓射大雕。",
    "俱往矣，数风流人物，还看今朝。",
]

POEM_ALT = (
    "题记：《沁园春·雪》毛泽东。"
    + "".join(POEM_COLS)
    + "自勉：做安静的软件，读豪放的词；愿手下的每一行，都不负今朝。"
)

SNOW_DESKTOP = [
    (516, 68, 1.6, 14, -2), (556, 132, 2.1, 18, -8), (602, 46, 1.3, 12, -5),
    (648, 96, 1.9, 16, -11), (690, 152, 1.4, 20, -4), (736, 54, 2.3, 15, -9),
    (782, 126, 1.5, 13, -6), (826, 78, 1.8, 17, -12), (868, 144, 2.0, 19, -3),
    (904, 58, 1.3, 14, -10), (462, 110, 1.7, 16, -1), (622, 174, 1.2, 21, -13),
    (762, 182, 1.6, 13, -5), (848, 184, 1.5, 18, -8), (528, 168, 1.4, 17, -6),
    (404, 136, 1.9, 15, -9),
]

SNOW_MOBILE = [
    (64, 66, 1.4, 14, -3), (118, 94, 1.8, 17, -9), (170, 58, 1.2, 12, -6),
    (222, 104, 1.6, 16, -11), (276, 72, 1.9, 18, -2), (324, 112, 1.3, 15, -8),
    (352, 60, 1.5, 20, -5), (92, 126, 1.5, 13, -10), (250, 132, 1.4, 19, -7),
    (308, 86, 1.2, 16, -4),
]


def snow_layer(t: str, flakes: list[tuple], dist: int) -> str:
    p = PALETTES[t]
    css = f'''<style>
    @keyframes snowfall {{
      0% {{ opacity: 0; transform: translate(0, 0); }}
      10% {{ opacity: .8; }}
      85% {{ opacity: .55; }}
      100% {{ opacity: 0; transform: translate(-20px, {dist}px); }}
    }}
    .flake {{ animation: snowfall linear infinite; }}
    @media (prefers-reduced-motion: reduce) {{
      .flake {{ animation: none; opacity: .4; }}
    }}
  </style>'''
    dots = []
    for x, y, r, dur, delay in flakes:
        dots.append(
            f'<circle class="flake" cx="{x}" cy="{y}" r="{r}" fill="{p["flake"]}" opacity=".55" '
            f'style="animation-duration:{dur}s;animation-delay:{delay}s"/>'
        )
    return css + "\n  " + "".join(dots)


def seal(t: str, x: float, y: float, size: float, rotate: float, fs: float) -> str:
    p = PALETTES[t]
    cx = x + size / 2
    return f'''<g transform="rotate({rotate} {cx} {y + size / 2})">
    <rect x="{x}" y="{y}" width="{size}" height="{size}" rx="{size * 0.12:.1f}" fill="{p["seal"]}"/>
    <rect x="{x + size * 0.08:.1f}" y="{y + size * 0.08:.1f}" width="{size * 0.84:.1f}" height="{size * 0.84:.1f}" rx="{size * 0.07:.1f}" stroke="{p["seal_ink"]}" stroke-width="1" opacity=".55"/>
    <text x="{cx:.1f}" y="{y + size * 0.42:.1f}" text-anchor="middle" font-family="{SERIF}" font-size="{fs}" font-weight="700" fill="{p["seal_ink"]}">今</text>
    <text x="{cx:.1f}" y="{y + size * 0.8:.1f}" text-anchor="middle" font-family="{SERIF}" font-size="{fs}" font-weight="700" fill="{p["seal_ink"]}">朝</text>
  </g>'''


def poem_desktop(t: str) -> str:
    p = PALETTES[t]
    w, h = 1012, 700
    parts = [
        mat_frame(t, w, h),
        sheet(t, 34, 28, 944, 644),
        tape(t, 132, 18, 118, 26, -3),
        f'<rect x="62" y="58" width="888" height="584" rx="5" stroke="{p["card_stroke"]}" stroke-width="1.3"/>',
        f'<rect x="68" y="64" width="876" height="572" rx="4" stroke="{p["card_stroke"]}" stroke-width="1" opacity=".5"/>',
        f'<circle cx="306" cy="456" r="96" fill="{p["sun"]}" opacity=".28"/>',
        f'<circle cx="306" cy="456" r="62" fill="{p["sun"]}" opacity=".8"/>',
        f'<path d="M62 614 L126 576 L180 600 L242 550 L310 604 L370 574 L434 610 L492 586 L492 642 L62 642 Z" fill="{p["mt_back"]}"/>',
        f'<path d="M62 628 L112 606 L170 624 L234 596 L298 626 L358 608 L422 630 L476 616 L492 624 L492 642 L62 642 Z" fill="{p["mt_front"]}"/>',
        f'<path d="M232 562 L242 550 L252 562 L245 558 L239 564 Z" fill="{p["card"]}" opacity=".85"/>',
        f'<path d="M360 586 L370 574 L381 586 L373 582 L367 588 Z" fill="{p["card"]}" opacity=".8"/>',
        f'<line x1="452" y1="98" x2="452" y2="574" stroke="{p["card_stroke"]}" stroke-width="1.2" stroke-dasharray="3 6"/>',
        snow_layer(t, SNOW_DESKTOP, 470),
        f'<circle cx="99" cy="95" r="4" fill="{p["seal"]}"/>',
        kicker(t, 111, 99, "01 · 题记"),
        f'<text x="92" y="164" font-family="{SERIF}" font-size="46" font-weight="700" letter-spacing="1" fill="{p["ink"]}">沁园春·雪</text>',
        f'<text x="94" y="198" font-family="{SERIF}" font-size="14" letter-spacing="1.5" fill="{p["muted"]}">毛泽东　一九三六年二月</text>',
        f'<line x1="92" y1="220" x2="342" y2="220" stroke="{p["card_stroke"]}" stroke-width="1.2"/>',
        seal(t, 92, 244, 56, -3, 18.5),
        f'<g font-family="{SERIF}" font-size="14.6" fill="{p["body"]}">'
        f'<text x="164" y="266">做安静的软件，读豪放的词；</text>'
        f'<text x="164" y="288">愿手下的每一行，都不负今朝。</text></g>',
        f'<text x="164" y="314" font-family="{SANS}" font-size="10.6" letter-spacing="1.2" fill="{p["muted"]}">—— 自勉</text>',
    ]
    for i, line in enumerate(POEM_COLS):
        cx = 912 - i * 47
        parts.append(
            f'<text x="{cx}" y="112" font-family="{SERIF}" font-size="21" font-weight="500" '
            f'fill="{p["ink"]}" style="writing-mode:vertical-rl;letter-spacing:4px">{escape(line)}</text>'
        )
    body = "\n  ".join(parts)
    return svg_doc(w, h, POEM_ALT, card_defs(t) + "\n  " + body)


def poem_mobile(t: str) -> str:
    p = PALETTES[t]
    w, h = 390, 544
    parts = [
        mat_frame(t, w, h, 24),
        sheet(t, 20, 22, 350, 500, 16),
        tape(t, 92, 13, 92, 22, -3),
        f'<rect x="36" y="38" width="318" height="468" rx="5" stroke="{p["card_stroke"]}" stroke-width="1.2"/>',
        f'<rect x="41" y="43" width="308" height="458" rx="4" stroke="{p["card_stroke"]}" stroke-width="1" opacity=".5"/>',
        snow_layer(t, SNOW_MOBILE, 380),
        f'<circle cx="62" cy="61" r="3.4" fill="{p["seal"]}"/>',
        kicker(t, 73, 65, "01 · 题记"),
        f'<text x="56" y="108" font-family="{SERIF}" font-size="34" font-weight="700" letter-spacing="1.5" fill="{p["ink"]}">沁园春·雪</text>',
        f'<text x="57" y="132" font-family="{SERIF}" font-size="12" letter-spacing="1" fill="{p["muted"]}">毛泽东　一九三六年二月</text>',
        f'<line x1="56" y1="148" x2="334" y2="148" stroke="{p["card_stroke"]}" stroke-width="1.1"/>',
    ]
    ys = [176, 199.4, 222.8, 246.2, 269.6, 303.0, 326.4, 349.8, 373.2, 396.6]
    for line, y in zip(POEM_COLS, ys):
        parts.append(
            f'<text x="56" y="{y:.1f}" font-family="{SERIF}" font-size="13.8" font-weight="500" fill="{p["ink"]}">{escape(line)}</text>'
        )
    parts += [
        f'<line x1="56" y1="418" x2="334" y2="418" stroke="{p["card_stroke"]}" stroke-width="1.1"/>',
        seal(t, 56, 434, 44, -3, 14.5),
        f'<g font-family="{SERIF}" font-size="12.4" fill="{p["body"]}">'
        f'<text x="110" y="450">做安静的软件，读豪放的词；</text>'
        f'<text x="110" y="470">愿手下的每一行，都不负今朝。</text></g>',
        f'<text x="110" y="488" font-family="{SANS}" font-size="9.8" letter-spacing="1" fill="{p["muted"]}">—— 自勉</text>',
    ]
    body = "\n  ".join(parts)
    return svg_doc(w, h, POEM_ALT, card_defs(t) + "\n  " + body)


# --------------------------------------------------------------------------- #
# 技术栈
# --------------------------------------------------------------------------- #
def toolkit_desktop(t: str) -> str:
    p = PALETTES[t]
    w, h = 1012, 352
    parts = [
        mat_frame(t, w, h),
        sheet(t, 34, 28, 944, 296),
        tape(t, 132, 18, 118, 26, -3),
        kicker(t, 74, 62, "03 · 技术栈"),
        f'<text x="74" y="102" font-family="{SANS}" font-size="28" font-weight="700" letter-spacing="-.3" fill="{p["ink"]}">案头常用的工具</text>',
        f'<text x="946" y="100" text-anchor="end" font-family="{SANS}" font-size="12.8" fill="{p["muted"]}">因问题而择，不为语言所限</text>',
    ]
    ys = [150, 190, 230, 270]
    for (label, pills), y in zip(TOOLKIT_ROWS, ys):
        parts.append(f'<text x="74" y="{y + 16}" font-family="{SANS}" font-size="13" font-weight="600" fill="{p["muted"]}">{label}</text>')
        flow, _ = pills_flow(t, pills, 168, y, 946, h=24, fs=12, gap=8)
        parts.append(flow)
    return svg_doc(w, h, "技术栈：移动端 Android、iOS、Flutter、Dart、Kotlin；服务端 Java、Python；前端 Web 前端、JavaScript；工程 Git、GitHub Actions、Docker。", card_defs(t) + "\n  " + "\n  ".join(parts))


def toolkit_mobile(t: str) -> str:
    p = PALETTES[t]
    w = 390
    x, right = 42, 348
    parts = [
        kicker(t, x, 52, "03 · 技术栈"),
        f'<text x="{x}" y="90" font-family="{SANS}" font-size="25" font-weight="700" letter-spacing="-.3" fill="{p["ink"]}">案头常用的工具</text>',
        f'<text x="{x}" y="112" font-family="{SANS}" font-size="12" fill="{p["muted"]}">因问题而择，不为语言所限</text>',
    ]
    cursor = 138
    for label, pills in TOOLKIT_ROWS:
        parts.append(f'<text x="{x}" y="{cursor + 9}" font-family="{SANS}" font-size="12.5" font-weight="600" fill="{p["muted"]}">{label}</text>')
        flow, bottom = pills_flow(t, pills, x, cursor + 18, right, h=24, fs=11.6, gap=7, row_gap=7)
        parts.append(flow)
        cursor = bottom + 24
    content_bottom = cursor - 24
    sheet_h = (content_bottom + 24) - 22
    h = round(22 + sheet_h + 22)
    body = "\n  ".join([
        mat_frame(t, w, h, 24),
        sheet(t, 20, 22, 350, sheet_h, 16),
        tape(t, 92, 13, 92, 22, -3),
        *parts,
    ])
    return svg_doc(w, h, "技术栈：移动端 Android、iOS、Flutter、Dart、Kotlin；服务端 Java、Python；前端 Web 前端、JavaScript；工程 Git、GitHub Actions、Docker。", card_defs(t) + "\n  " + body)


# --------------------------------------------------------------------------- #
# 作品卡（由 sync_profile.py 传入实时数据）
# --------------------------------------------------------------------------- #
def fallback_works_data(cfg: dict) -> dict:
    notes = cfg.get("project_notes") or {}
    if notes:
        name, note = next(iter(notes.items()))
        if isinstance(note, str):
            note = {"summary": note}
        return {
            "name": name,
            "alias": note.get("alias") or "",
            "title": note.get("alias") or name,
            "desc": note.get("summary") or "",
            "highlights": [tuple(h) for h in note.get("highlights") or [] if isinstance(h, (list, tuple)) and len(h) >= 2],
            "extra": note.get("extra") or "",
            "stack": note.get("stack") or [],
            "updated": "—",
            "stars": 0,
            "others": [],
        }
    return {
        "name": "oliverbuddy", "alias": "", "title": "作品",
        "desc": "暂无符合筛选规则的公开仓库。",
        "highlights": [], "extra": "", "stack": [], "updated": "—", "stars": 0, "others": [],
    }


def works_desktop(t: str, data: dict) -> str:
    p = PALETTES[t]
    w = 1012
    x, right = 74, 946
    max_w = right - x
    parts = [kicker(t, x, 64, "02 · 作品")]
    title = data.get("title") or data.get("name") or "作品"
    parts.append(f'<text x="{x}" y="108" font-family="{SANS}" font-size="31" font-weight="700" letter-spacing="-.3" fill="{p["ink"]}">{escape(title)}</text>')
    if data.get("alias") and data.get("name"):
        cx = x + text_width(title, 31) + 14
        repo = data["name"]
        cw = round(text_width(repo, 11.5) + 22)
        parts.append(
            f'<rect x="{cx:.1f}" y="84" width="{cw}" height="26" rx="7" fill="{p["soft"]}"/>'
            f'<text x="{cx + 11:.1f}" y="101" font-family="{MONO}" font-size="11.5" font-weight="600" fill="{p["soft_ink"]}">{escape(repo)}</text>'
        )
    sub = f'更新于 {data.get("updated", "—")}'
    if data.get("stars"):
        sub += f' · ★ {data["stars"]}'
    parts.append(f'<text x="{x}" y="140" font-family="{SANS}" font-size="12.8" fill="{p["muted"]}">{escape(sub)}</text>')

    desc_lines = wrap_text(data.get("desc") or "", 15.2, max_w)[:2]
    cursor = 172
    for line in desc_lines:
        parts.append(f'<text x="{x}" y="{cursor}" font-family="{SANS}" font-size="15.2" fill="{p["body"]}">{escape(line)}</text>')
        cursor += 25
    cursor = cursor - 25 + 24

    highlights = data.get("highlights") or []
    col_w = (max_w - 22) / 2
    for i in range(0, len(highlights), 2):
        pair = highlights[i:i + 2]
        row_cells = []
        for j, (ht, hd) in enumerate(pair):
            cell_x = x + j * (col_w + 22)
            lines = wrap_text(hd, 13.4, col_w - 40)[:2]
            cell_h = 49 + (len(lines) - 1) * 21 + 16
            row_cells.append((cell_x, cell_h, ht, lines))
        row_h = max(c[1] for c in row_cells)
        for cell_x, _, ht, lines in row_cells:
            parts.append(f'<rect x="{cell_x:.1f}" y="{cursor}" width="{col_w:.1f}" height="{row_h}" rx="12" fill="{p["cell"]}" stroke="{p["card_stroke"]}"/>')
            parts.append(f'<circle cx="{cell_x + 20:.1f}" cy="{cursor + 22}" r="3.2" fill="{p["accent"]}"/>')
            parts.append(f'<text x="{cell_x + 30:.1f}" y="{cursor + 27}" font-family="{SANS}" font-size="14.5" font-weight="700" fill="{p["ink"]}">{escape(ht)}</text>')
            for k, line in enumerate(lines):
                parts.append(f'<text x="{cell_x + 17:.1f}" y="{cursor + 49 + k * 21}" font-family="{SANS}" font-size="13.4" fill="{p["body"]}">{escape(line)}</text>')
        cursor += row_h + 14
    cursor = cursor - 14 + 16

    parts.append(f'<line x1="{x}" y1="{cursor}" x2="{right}" y2="{cursor}" stroke="{p["card_stroke"]}" stroke-width="1.2"/>')
    cursor += 26

    extra = data.get("extra") or ""
    if extra:
        for line in wrap_text(extra, 12.6, max_w)[:2]:
            parts.append(f'<text x="{x}" y="{cursor}" font-family="{SANS}" font-size="12.6" fill="{p["body"]}">{escape(line)}</text>')
            cursor += 20
        cursor += 8

    flow, bottom = pills_flow(t, data.get("stack") or [], x, cursor, right, h=24, fs=12, gap=8)
    if bottom > cursor:
        parts.append(flow)
        cursor = bottom + 18

    others = data.get("others") or []
    if others:
        text = "其他作品：" + " · ".join(others)
        for line in wrap_text(text, 12.4, max_w)[:2]:
            parts.append(f'<text x="{x}" y="{cursor + 8}" font-family="{SANS}" font-size="12.4" fill="{p["muted"]}">{escape(line)}</text>')
            cursor += 19
        cursor -= 19
    content_bottom = cursor + 8
    sheet_h = (content_bottom + 26) - 28
    h = round(28 + sheet_h + 28)
    body = "\n  ".join([
        mat_frame(t, w, h),
        sheet(t, 34, 28, 944, sheet_h),
        tape(t, 132, 18, 118, 26, -3),
        *parts,
    ])
    return svg_doc(w, h, f"作品：{title}（{data.get('name', '')}）。{data.get('desc', '')}", card_defs(t) + "\n  " + body)


def works_mobile(t: str, data: dict) -> str:
    p = PALETTES[t]
    w = 390
    x, right = 42, 348
    max_w = right - x
    parts = [kicker(t, x, 52, "02 · 作品")]
    title = data.get("title") or data.get("name") or "作品"
    parts.append(f'<text x="{x}" y="88" font-family="{SANS}" font-size="27" font-weight="700" letter-spacing="-.3" fill="{p["ink"]}">{escape(title)}</text>')
    cursor = 102
    if data.get("alias") and data.get("name"):
        repo = data["name"]
        cw = round(text_width(repo, 10.8) + 20)
        parts.append(f'<rect x="{x}" y="{cursor}" width="{cw}" height="22" rx="6" fill="{p["soft"]}"/>')
        parts.append(f'<text x="{x + 10}" y="{cursor + 14.6}" font-family="{MONO}" font-size="10.8" font-weight="600" fill="{p["soft_ink"]}">{escape(repo)}</text>')
        cursor += 36
    else:
        cursor += 6
    sub = f'更新于 {data.get("updated", "—")}'
    if data.get("stars"):
        sub += f' · ★ {data["stars"]}'
    parts.append(f'<text x="{x}" y="{cursor}" font-family="{SANS}" font-size="12" fill="{p["muted"]}">{escape(sub)}</text>')
    cursor += 28

    for line in wrap_text(data.get("desc") or "", 13.2, max_w)[:4]:
        parts.append(f'<text x="{x}" y="{cursor}" font-family="{SANS}" font-size="13.2" fill="{p["body"]}">{escape(line)}</text>')
        cursor += 20.5
    cursor = cursor - 20.5 + 20

    highlights = data.get("highlights") or []
    for ht, hd in highlights:
        lines = wrap_text(hd, 12.4, max_w - 36)[:3]
        cell_h = 42 + len(lines) * 19.5 + 8
        parts.append(f'<rect x="{x}" y="{cursor}" width="{max_w}" height="{cell_h:.1f}" rx="12" fill="{p["cell"]}" stroke="{p["card_stroke"]}"/>')
        parts.append(f'<circle cx="{x + 17}" cy="{cursor + 21}" r="3" fill="{p["accent"]}"/>')
        parts.append(f'<text x="{x + 26}" y="{cursor + 25.5}" font-family="{SANS}" font-size="13.5" font-weight="700" fill="{p["ink"]}">{escape(ht)}</text>')
        for k, line in enumerate(lines):
            parts.append(f'<text x="{x + 17}" y="{cursor + 46 + k * 19.5:.1f}" font-family="{SANS}" font-size="12.4" fill="{p["body"]}">{escape(line)}</text>')
        cursor += cell_h + 10
    cursor = cursor - 10 + 14

    parts.append(f'<line x1="{x}" y1="{cursor}" x2="{right}" y2="{cursor}" stroke="{p["card_stroke"]}" stroke-width="1.1"/>')
    cursor += 24

    extra = data.get("extra") or ""
    if extra:
        for line in wrap_text(extra, 11.8, max_w)[:3]:
            parts.append(f'<text x="{x}" y="{cursor}" font-family="{SANS}" font-size="11.8" fill="{p["body"]}">{escape(line)}</text>')
            cursor += 19
        cursor += 6

    flow, bottom = pills_flow(t, data.get("stack") or [], x, cursor, right, h=24, fs=11.6, gap=7, row_gap=7)
    if bottom > cursor:
        parts.append(flow)
        cursor = bottom + 16

    others = data.get("others") or []
    if others:
        text = "其他作品：" + " · ".join(others)
        for line in wrap_text(text, 11.6, max_w)[:2]:
            parts.append(f'<text x="{x}" y="{cursor}" font-family="{SANS}" font-size="11.6" fill="{p["muted"]}">{escape(line)}</text>')
            cursor += 18
        cursor -= 18
    content_bottom = cursor + 6
    sheet_h = (content_bottom + 24) - 22
    h = round(22 + sheet_h + 22)
    body = "\n  ".join([
        mat_frame(t, w, h, 24),
        sheet(t, 20, 22, 350, sheet_h, 16),
        tape(t, 92, 13, 92, 22, -3),
        *parts,
    ])
    return svg_doc(w, h, f"作品：{title}（{data.get('name', '')}）。{data.get('desc', '')}", card_defs(t) + "\n  " + body)


def works_documents(data: dict) -> dict[str, str]:
    out: dict[str, str] = {}
    for t in ("light", "dark"):
        out[f"assets/works-desktop-{t}.svg"] = works_desktop(t, data)
        out[f"assets/works-mobile-{t}.svg"] = works_mobile(t, data)
    return out


# --------------------------------------------------------------------------- #
# 数据卡
# --------------------------------------------------------------------------- #
STATS_META = [
    ("s-repos", "公开仓库", "01", "blue"),
    ("s-followers", "关注者", "07", "green"),
    ("s-stars", "累计 Star", "00", "amber"),
    ("s-updated", "最近更新", "2026.12.14", "purple"),
]


def stats_desktop(t: str) -> str:
    p = PALETTES[t]
    w, h = 1012, 188
    cells = []
    xs = [44, 281, 518, 755]
    for (sid, label, value, kind), x in zip(STATS_META, xs):
        bg, fg, bd, dot = p["chips"][kind]
        big = 40 if sid != "s-updated" else 26
        baseline = 124 if sid != "s-updated" else 120
        cells.append(
            f'<circle cx="{x + 3}" cy="72" r="3.4" fill="{dot}"/>'
            f'<text x="{x + 13}" y="76" font-family="{SANS}" font-size="11.5" letter-spacing=".8" fill="{p["muted"]}">{label}</text>'
            f'<text id="{sid}" x="{x}" y="{baseline}" font-family="{SANS}" font-size="{big}" font-weight="700" letter-spacing="{-.6 if big == 40 else 0}" fill="{p["ink"]}">{value}</text>'
        )
    seps = "".join(
        f'<line x1="{sx}" y1="58" x2="{sx}" y2="140" stroke="{p["card_stroke"]}" stroke-width="1.3" stroke-dasharray="3 4"/>'
        for sx in (262.5, 499.5, 736.5)
    )
    body = "\n  ".join([
        mat_frame(t, w, h, 22),
        kicker(t, 44, 40, "04 · 数据"),
        seps,
        *cells,
    ])
    return svg_doc(w, h, "GitHub 数据：公开仓库、关注者、累计 Star 与最近更新。", card_defs(t, shadow=False) + "\n  " + body)


def stats_mobile(t: str) -> str:
    p = PALETTES[t]
    w, h = 390, 244
    cells = []
    layout = [(34, 76, "s-repos"), (208, 76, "s-followers"), (34, 162, "s-stars"), (208, 162, "s-updated")]
    for (sid, label, value, kind), (x, label_y, _) in zip(STATS_META, layout):
        bg, fg, bd, dot = p["chips"][kind]
        big = 38 if sid != "s-updated" else 21
        val_y = label_y + 42 if sid != "s-updated" else label_y + 38
        cells.append(
            f'<circle cx="{x + 3}" cy="{label_y - 4}" r="3" fill="{dot}"/>'
            f'<text x="{x + 12}" y="{label_y}" font-family="{SANS}" font-size="10.8" letter-spacing=".6" fill="{p["muted"]}">{label}</text>'
            f'<text id="{sid}" x="{x}" y="{val_y}" font-family="{SANS}" font-size="{big}" font-weight="700" letter-spacing="-.4" fill="{p["ink"]}">{value}</text>'
        )
    seps = (
        f'<line x1="196" y1="62" x2="196" y2="212" stroke="{p["card_stroke"]}" stroke-width="1.3" stroke-dasharray="3 4"/>'
        f'<line x1="24" y1="142" x2="366" y2="142" stroke="{p["card_stroke"]}" stroke-width="1.3" stroke-dasharray="3 4"/>'
    )
    body = "\n  ".join([
        mat_frame(t, w, h, 20),
        kicker(t, 34, 40, "04 · 数据"),
        seps,
        *cells,
    ])
    return svg_doc(w, h, "GitHub 数据：公开仓库、关注者、累计 Star 与最近更新。", card_defs(t, shadow=False) + "\n  " + body)


# --------------------------------------------------------------------------- #
# 联系
# --------------------------------------------------------------------------- #
def contact_desktop(t: str) -> str:
    p = PALETTES[t]
    w, h = 1012, 260
    body = "\n  ".join([
        mat_frame(t, w, h),
        sheet(t, 34, 28, 944, 204),
        tape(t, 132, 18, 118, 26, -3),
        kicker(t, 74, 62, "05 · 联系"),
        f'<text x="74" y="104" font-family="{SANS}" font-size="28" font-weight="700" letter-spacing="-.3" fill="{p["ink"]}">联系</text>',
        f'<text x="74" y="140" font-family="{SANS}" font-size="13.8" fill="{p["body"]}">聊技术、谈工具，或一起做点小事——写信即可。</text>',
        f'<text x="74" y="180" font-family="{MONO}" font-size="21" font-weight="700" fill="{p["accent"]}">qiwei0727@163.com</text>',
        f'<text x="946" y="212" text-anchor="end" font-family="{SANS}" font-size="11.2" fill="{p["muted"]}">封面与卡片均为手写 SVG · 数据每日 11:17 自动同步（不含本主页）</text>',
    ])
    return svg_doc(w, h, "联系：聊技术、谈工具，或一起做点小事——写信即可。qiwei0727@163.com", card_defs(t) + "\n  " + body)


def contact_mobile(t: str) -> str:
    p = PALETTES[t]
    w, h = 390, 302
    body = "\n  ".join([
        mat_frame(t, w, h, 24),
        sheet(t, 20, 22, 350, 236, 16),
        tape(t, 92, 13, 92, 22, -3),
        kicker(t, 42, 52, "05 · 联系"),
        f'<text x="42" y="90" font-family="{SANS}" font-size="25" font-weight="700" letter-spacing="-.3" fill="{p["ink"]}">联系</text>',
        f'<g font-family="{SANS}" font-size="12.6" fill="{p["body"]}">'
        f'<text x="42" y="122">聊技术、谈工具，</text>'
        f'<text x="42" y="142">或一起做点小事 —— 写信即可。</text></g>',
        f'<text x="42" y="180" font-family="{MONO}" font-size="16.5" font-weight="700" fill="{p["accent"]}">qiwei0727@163.com</text>',
        f'<g font-family="{SANS}" font-size="10.8" fill="{p["muted"]}">'
        f'<text x="42" y="214">封面与卡片均为手写 SVG</text>'
        f'<text x="42" y="232">数据每日 11:17 自动同步，不含本主页</text></g>',
    ])
    return svg_doc(w, h, "联系：聊技术、谈工具，或一起做点小事——写信即可。qiwei0727@163.com", card_defs(t) + "\n  " + body)


# --------------------------------------------------------------------------- #
# 入口
# --------------------------------------------------------------------------- #
def build_all(include_works: bool = True) -> dict[str, str]:
    outputs: dict[str, str] = {}
    for t in ("light", "dark"):
        outputs[f"assets/cover-desktop-{t}.svg"] = cover_desktop(t)
        outputs[f"assets/cover-mobile-{t}.svg"] = cover_mobile(t)
        outputs[f"assets/poem-desktop-{t}.svg"] = poem_desktop(t)
        outputs[f"assets/poem-mobile-{t}.svg"] = poem_mobile(t)
        outputs[f"assets/toolkit-desktop-{t}.svg"] = toolkit_desktop(t)
        outputs[f"assets/toolkit-mobile-{t}.svg"] = toolkit_mobile(t)
        outputs[f"assets/stats-desktop-{t}.svg"] = stats_desktop(t)
        outputs[f"assets/stats-mobile-{t}.svg"] = stats_mobile(t)
        outputs[f"assets/contact-desktop-{t}.svg"] = contact_desktop(t)
        outputs[f"assets/contact-mobile-{t}.svg"] = contact_mobile(t)
    if include_works:
        cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
        outputs.update(works_documents(fallback_works_data(cfg)))
    for slug, label, bg, fg, bd, dot in PILLS:
        outputs[f"assets/pills/{slug}.svg"] = pill_svg(label, bg, fg, bd, dot)
    return outputs


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    PILLS_DIR.mkdir(parents=True, exist_ok=True)
    outputs = build_all()
    keep = {Path(rel).name for rel in outputs if rel.startswith("assets/pills/")}
    for old in PILLS_DIR.glob("*.svg"):
        if old.name not in keep:
            old.unlink()
    keep_cards = {Path(rel).name for rel in outputs if rel.startswith("assets/") and rel.count("/") == 1}
    for old in ASSETS.glob("*.svg"):
        if old.name not in keep_cards:
            old.unlink()
    for rel, content in outputs.items():
        path = ROOT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    print(f"wrote {len(outputs)} asset(s)")


if __name__ == "__main__":
    main()
