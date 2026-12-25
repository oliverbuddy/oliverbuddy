#!/usr/bin/env python3
"""生成主页的整套纸感卡片：封面、题记、技术栈、提交记录、联系。

设计 token（配色、字体、圆角）集中在本文件顶部；改主题只改 token，
再运行 `python3 scripts/build_visuals.py` 重新产出 assets/ 下的 SVG。
封面的日期/起始年与提交记录卡由 sync_profile.py 回填。
"""
from __future__ import annotations

import re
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
SERIF = (
    "'Songti SC', 'STSong', 'Noto Serif CJK SC', 'Source Han Serif SC', 'SimSun', "
    "'Times New Roman', serif"
)

# fmt: off
PALETTES = {
    "light": {
        "mat": "#F3EEE2", "mat_stroke": "#E3DAC8", "dot": "#D8CEBA",
        "card": "#FFFDF8", "card_stroke": "#E9DFCC", "cell": "#FBF6EC",
        "ink": "#23211C", "body": "#4B453C", "muted": "#766D60",
        "accent": "#0A6CFF", "soft": "#E1EEFF", "soft_ink": "#0A5BD6",
        "tape": "#BBD7FF", "tape_op": ".92", "stripe": "#FFFFFF", "stripe_op": ".55",
        "sticky": "#FFEFA6", "sticky_stroke": "#EDD87F", "sticky_ink": "#463809",
        "sticky_muted": "#6F5A1B", "sticky_box": "#B79A3F",
        "icon_bg": "#1E1D1B", "icon_stroke": "#1E1D1B",
        "shadow": "#4A3A1C", "shadow_op": ".22",
        "status": "#2E9E57", "hilite_op": ".20", "stamp_op": ".62",
        "seal": "#B63A2C", "seal_ink": "#FFF8EC",
        "rec": ["#EFE8DA", "#D6E1F7", "#A9C5F6", "#5F97F5", "#0A6CFF"],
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
        "seal": "#B84A39", "seal_ink": "#FFF3E2",
        "rec": ["#2B2824", "#23314A", "#2D4C82", "#4A79CC", "#7DB2FF"],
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
    ("android", "Android 原生", "#DFF4E1", "#1D6B32", "#B7E2BD", "#3DDC84"),
    ("ios", "iOS 原生", "#ECE9E2", "#3A352C", "#DAD3C4", "#6E6658"),
    ("flutter", "Flutter 跨端", "#E3F0FF", "#1B56A8", "#BCD6F8", "#2F80ED"),
    ("dart", "Dart", "#DDF4F0", "#0D665C", "#B3E2D9", "#14B8A6"),
    ("miniprogram", "小程序", "#E3F5E8", "#1E6B3A", "#B9E3C6", "#3FAE5A"),
    ("web", "Web 前端", "#DDF3F6", "#0E6270", "#B4E1E8", "#18A5B8"),
    ("java", "Java", "#FFE9D6", "#8F4712", "#F4CDAC", "#E07B39"),
    ("go", "Go", "#DFF4F7", "#0E5F73", "#B3E2EA", "#00ADD8"),
    ("nodejs", "Node.js", "#E6F5E1", "#2E5E1F", "#C2E3B7", "#5FA04E"),
    ("python", "Python", "#E3F2DC", "#28632B", "#C0E2B7", "#3C8C40"),
    ("ble", "BLE 低功耗蓝牙", "#E6EEFF", "#2748A8", "#C2D1F8", "#3B6FF5"),
    ("mqtt", "MQTT 消息协议", "#EDE5FF", "#5733A8", "#D2C2F5", "#8054E8"),
    ("provisioning", "设备配网与绑定", "#FFEBDC", "#8A4A10", "#F5CDB0", "#E08A3C"),
    ("ota", "OTA 固件升级", "#DFF3EE", "#0F615A", "#B4E1D8", "#1FA795"),
    ("ai-app", "AI 应用开发", "#FFE8F0", "#9C2A5C", "#F6C4D8", "#E0558D"),
    ("ai-deploy", "AI 工程化部署", "#E8ECFF", "#2C3F9E", "#C5CDF7", "#5269E8"),
    ("ai-agent", "AI Agent 开发", "#F3E8FF", "#5A2A9E", "#DCC4F5", "#9558E8"),
    ("git", "Git", "#FDE7DC", "#96411C", "#F6C9B3", "#F05033"),
    ("github-actions", "GitHub Actions", "#E6EDF5", "#264B6B", "#C4D5E6", "#2F81F7"),
    ("ci-cd", "CI/CD", "#EEF1F8", "#2E3D5C", "#CDD8EA", "#5B7BA8"),
    ("docker", "Docker", "#DDEDFB", "#165D8C", "#B3D6F0", "#2496ED"),
]

TOOLKIT_ROWS = [
    ("端侧与跨端", ["Android 原生", "iOS 原生", "Flutter 跨端", "Dart", "小程序", "Web 前端"]),
    ("设备互联", ["BLE 低功耗蓝牙", "MQTT 消息协议", "设备配网与绑定", "OTA 固件升级"]),
    ("服务端开发", ["Java", "Go", "Node.js", "Python"]),
    ("AI 工程", ["AI 应用开发", "AI 工程化部署", "AI Agent 开发"]),
    ("工程与交付", ["Git", "GitHub Actions", "CI/CD", "Docker"]),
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
    items = [("读厚一本书", True), ("写瘦一段码", True), ("去远处看看", False)]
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
    <text x="{row_x + 2}" y="{title_y}" font-family="{SANS}" font-size="{title_fs}" font-weight="700" fill="{p["sticky_ink"]}">近期小愿</text>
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
    """章节标记：朱砂小圆点 + 等宽小字，四张卡统一。"""
    p = PALETTES[t]
    return (
        f'<circle cx="{x + 4:.1f}" cy="{y - 3.8:.1f}" r="3.6" fill="{p["seal"]}"/>'
        f'<text x="{x + 15}" y="{y}" font-family="{MONO}" font-size="10.6" letter-spacing="1.5" '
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
    <rect x="46" y="64" width="628" height="366" rx="18" fill="{p["card"]}" stroke="{p["card_stroke"]}" filter="url(#cardShadow)"/>
    {tape(t, 164, 49, 132, 30, -3)}
    <rect x="84" y="88" width="96" height="24" rx="7" fill="{p["soft"]}"/>
    <text x="132" y="104.6" text-anchor="middle" font-family="{SANS}" font-size="11.5" font-weight="600" fill="{p["soft_ink"]}">手帐 · 公开版</text>
    <text x="636" y="104.2" text-anchor="end" font-family="{MONO}" font-size="11" fill="{p["muted"]}"><tspan fill="{p["status"]}" font-size="8.5">●</tspan> <tspan id="v-today">2026.12.17 周四</tspan> · 已保存</text>
    <text x="84" y="172" font-family="{SANS}" font-size="50" font-weight="700" letter-spacing="-.5" fill="{p["ink"]}">我写软件，</text>
    <rect x="79" y="202" width="452" height="24" rx="5" fill="{p["accent"]}" fill-opacity="{p["hilite_op"]}"/>
    <text x="84" y="224" font-family="{SANS}" font-size="50" font-weight="700" letter-spacing="-.5" fill="{p["ink"]}">也替人守一页安静。</text>
    <g font-family="{SANS}" font-size="14" fill="{p["body"]}">
      <text x="84" y="272">我是 Oliver。移动端、跨平台、Web 与小程序都做过，</text>
      <text x="84" y="293">IoT 设备端做过 BLE / MQTT / 配网与绑定 / OTA，</text>
      <text x="84" y="314">服务端做过 Java / Go / Node.js / Python；AI 侧做过</text>
      <text x="84" y="335">应用、工程化部署与 Agent。先定边界，再做取舍。</text>
    </g>
    {chip_row(t, 84, 352, [("v13.0", "amber"), ("物联网", "blue"), ("AI", "green"), ("端到端", "purple")])}
  </g>'''
    decor = f'''{tool_icon(t, 782, 54, 1, 5)}
  <g transform="rotate(4 830 180)">
    <rect x="783" y="166" width="94" height="28" rx="9" fill="{p["chips"]["amber"][0]}" stroke="{p["chips"]["amber"][2]}"/>
    <text x="830" y="185" text-anchor="middle" font-family="{SANS}" font-size="12.3" font-weight="600" fill="{p["chips"]["amber"][1]}">写软件的人</text>
  </g>
  {sticky_note(t, 702, 204, 246, 148, 3.2, False)}
  {stamp(t, 884, 414, 50, "desktop")}'''
    body = cover_defs(t) + "\n  " + strips + "\n  " + card + "\n  " + decor
    return svg_doc(w, h, "封面：我写软件，也替人守一页安静。我是 Oliver。移动端、跨平台、Web 与小程序都做过，IoT 设备端做过 BLE / MQTT / 配网与绑定 / OTA，服务端做过 Java / Go / Node.js / Python，AI 应用、工程化部署与 Agent；先定边界，再做取舍。标签：v13.0、物联网、AI、端到端。", body)


def cover_mobile(t: str) -> str:
    p = PALETTES[t]
    w, h = 390, 580
    strips = f'<rect x="2" y="2" width="386" height="576" rx="24" fill="{p["mat"]}" stroke="{p["mat_stroke"]}" stroke-width="1.4"/><rect x="2" y="2" width="386" height="576" rx="24" fill="url(#dots)"/>'
    card = f'''<g transform="rotate(-.9 195 245)">
    <rect x="18" y="58" width="354" height="320" rx="16" fill="{p["card"]}" stroke="{p["card_stroke"]}" filter="url(#cardShadow)"/>
    {tape(t, 62, 43, 96, 23, -3)}
    <rect x="40" y="82" width="86" height="21" rx="6" fill="{p["soft"]}"/>
    <text x="83" y="96.6" text-anchor="middle" font-family="{SANS}" font-size="10.2" font-weight="600" fill="{p["soft_ink"]}">手帐 · 公开版</text>
    <text x="304" y="97.2" text-anchor="end" font-family="{MONO}" font-size="9.4" fill="{p["muted"]}"><tspan fill="{p["status"]}" font-size="7.6">●</tspan> <tspan id="v-today">2026.12.17 周四</tspan> · 已保存</text>
    <text x="40" y="150" font-family="{SANS}" font-size="33" font-weight="700" letter-spacing="-.4" fill="{p["ink"]}">我写软件，</text>
    <rect x="37" y="172" width="300" height="18" rx="4" fill="{p["accent"]}" fill-opacity="{p["hilite_op"]}"/>
    <text x="40" y="188" font-family="{SANS}" font-size="33" font-weight="700" letter-spacing="-.4" fill="{p["ink"]}">也替人守一页安静。</text>
    <g font-family="{SANS}" font-size="12.6" fill="{p["body"]}">
      <text x="40" y="212">我是 Oliver。移动端、跨平台、Web 与</text>
      <text x="40" y="232">小程序都做过；IoT 设备端做过 BLE /</text>
      <text x="40" y="252">MQTT / 配网与绑定 / OTA，服务端做过</text>
      <text x="40" y="272">Java / Go / Node.js / Python，也做过 AI</text>
      <text x="40" y="292">应用、工程化部署与 Agent；先定边界，</text>
      <text x="40" y="312">再做取舍。</text>
    </g>
    {chip_row(t, 40, 326, [("v13.0", "amber"), ("物联网", "blue"), ("AI", "green")], h=25, fs=11.2, gap=8)}
  </g>'''
    decor = f'''{tool_icon(t, 320, 78, 0.66, 7)}
  {sticky_note(t, 198, 404, 176, 118, 2.8, True)}
  {stamp(t, 78, 512, 42, "mobile")}'''
    body = cover_defs(t) + "\n  " + strips + "\n  " + card + "\n  " + decor
    return svg_doc(w, h, "封面：我写软件，也替人守一页安静。我是 Oliver。移动端、跨平台、Web 与小程序都做过，IoT 设备端做过 BLE / MQTT / 配网与绑定 / OTA，服务端做过 Java / Go / Node.js / Python，AI 应用、工程化部署与 Agent；先定边界，再做取舍。标签：v13.0、物联网、AI。", body)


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
        kicker(t, 96, 99, "01 · 题记"),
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
        kicker(t, 58, 65, "01 · 题记"),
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
    w, h = 1012, 392
    parts = [
        mat_frame(t, w, h),
        sheet(t, 34, 28, 944, 336),
        tape(t, 132, 18, 118, 26, -3),
        kicker(t, 74, 62, "02 · 技术栈"),
        f'<text x="74" y="102" font-family="{SANS}" font-size="28" font-weight="700" letter-spacing="-.3" fill="{p["ink"]}">键盘到过的地方</text>',
        f'<text x="946" y="100" text-anchor="end" font-family="{SANS}" font-size="12.8" fill="{p["muted"]}">端到端视角：按边界选型，以取舍架构</text>',
    ]
    ys = [146, 184, 222, 260, 298]
    for (label, pills), y in zip(TOOLKIT_ROWS, ys):
        parts.append(f'<text x="74" y="{y + 16}" font-family="{SANS}" font-size="13" font-weight="600" fill="{p["muted"]}">{label}</text>')
        flow, _ = pills_flow(t, pills, 168, y, 946, h=24, fs=12, gap=8)
        parts.append(flow)
    return svg_doc(w, h, "技术栈：移动与前端 Android、iOS、Flutter、Dart、小程序、Web 前端；后端 Java、Go、Node.js、Python；物联网 蓝牙 BLE、MQTT、设备配网、OTA；AI AI 应用、AI 部署、AI Agent；工程 Git、GitHub Actions、Docker。", card_defs(t) + "\n  " + "\n  ".join(parts))


def toolkit_mobile(t: str) -> str:
    p = PALETTES[t]
    w = 390
    x, right = 42, 348
    parts = [
        kicker(t, x, 52, "02 · 技术栈"),
        f'<text x="{x}" y="90" font-family="{SANS}" font-size="25" font-weight="700" letter-spacing="-.3" fill="{p["ink"]}">键盘到过的地方</text>',
        f'<text x="{x}" y="112" font-family="{SANS}" font-size="12" fill="{p["muted"]}">端到端视角：按边界选型，以取舍架构</text>',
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
    return svg_doc(w, h, "技术栈：移动与前端 Android、iOS、Flutter、Dart、小程序、Web 前端；后端 Java、Go、Node.js、Python；物联网 蓝牙 BLE、MQTT、设备配网、OTA；AI AI 应用、AI 部署、AI Agent；工程 Git、GitHub Actions、Docker。", card_defs(t) + "\n  " + body)


# --------------------------------------------------------------------------- #
# 提交记录卡（数据由 sync_profile.py 从公开贡献日历抓取后回填）
# --------------------------------------------------------------------------- #
def default_records_data() -> dict:
    from datetime import date, timedelta

    end = date.today()
    start = end - timedelta(days=364)
    return {
        "weeks": [[0] * 7 for _ in range(53)],
        "total": 0,
        "longest": 0,
        "month_marks": [],
        "range": f"{start:%Y.%m} — {end:%Y.%m}",
    }


def records_cells(t: str, weeks: list, x0: float, y0: float, step: float, cell: float, r: float, max_cols: int) -> str:
    colors = PALETTES[t]["rec"]
    out = []
    for wi, week in enumerate(weeks[:max_cols]):
        for di, lvl in enumerate(week[:7]):
            if lvl is None or lvl < 0:
                continue
            fill = colors[min(int(lvl), 4)]
            out.append(
                f'<rect x="{x0 + wi * step:.1f}" y="{y0 + di * step:.1f}" width="{cell}" height="{cell}" rx="{r}" fill="{fill}"/>'
            )
    return "".join(out)


def records_desktop(t: str, data: dict) -> str:
    p = PALETTES[t]
    w, h = 1012, 352
    weeks = data.get("weeks") or []
    total = int(data.get("total") or 0)
    longest = int(data.get("longest") or 0)
    parts = [
        mat_frame(t, w, h),
        sheet(t, 34, 28, 944, 296),
        tape(t, 132, 18, 118, 26, -3),
        kicker(t, 74, 62, "03 · 提交记录"),
        f'<text x="74" y="102" font-family="{SANS}" font-size="28" font-weight="700" letter-spacing="-.3" fill="{p["ink"]}">这一年的提交记录</text>',
        f'<text x="946" y="100" text-anchor="end" font-family="{SANS}" font-size="12.8" fill="{p["muted"]}">共 {total} 次提交 · 最长连续 {longest} 天</text>',
    ]
    # 热力图两端与正文列对齐：左起标题轴 74，右至读数右缘 946
    cols, cell = 53, 12
    left, right = 74, 946
    step = (right - left - cell) / (cols - 1)
    for wi, label in data.get("month_marks") or []:
        wi = int(wi)
        if 0 <= wi < cols:
            parts.append(
                f'<text x="{left + wi * step:.1f}" y="136" font-family="{MONO}" font-size="10" fill="{p["muted"]}">{escape(label)}</text>'
            )
    parts.append(records_cells(t, weeks, left, 150, step, cell, 3, cols))
    # 图例与区间
    parts.append(f'<text x="74" y="288" font-family="{SANS}" font-size="11" fill="{p["muted"]}">少</text>')
    for i, fill in enumerate(p["rec"]):
        parts.append(f'<rect x="{98 + i * 15}" y="278" width="11" height="11" rx="2.6" fill="{fill}"/>')
    parts.append(f'<text x="{98 + 5 * 15 + 3}" y="288" font-family="{SANS}" font-size="11" fill="{p["muted"]}">多</text>')
    parts.append(
        f'<text x="946" y="288" text-anchor="end" font-family="{MONO}" font-size="10.5" fill="{p["muted"]}">{escape(str(data.get("range") or ""))}</text>'
    )
    alt = f"提交记录：近一年共 {total} 次提交，最长连续 {longest} 天，颜色越深提交越频繁。"
    return svg_doc(w, h, alt, card_defs(t) + "\n  " + "\n  ".join(parts))


def records_mobile(t: str, data: dict) -> str:
    p = PALETTES[t]
    w, h = 390, 364
    weeks = data.get("weeks") or []
    total = int(data.get("total") or 0)
    longest = int(data.get("longest") or 0)
    parts = [
        mat_frame(t, w, h, 24),
        sheet(t, 20, 22, 350, 320, 16),
        tape(t, 92, 13, 92, 22, -3),
        kicker(t, 42, 52, "03 · 提交记录"),
        f'<text x="42" y="88" font-family="{SANS}" font-size="25" font-weight="700" letter-spacing="-.3" fill="{p["ink"]}">这一年的提交记录</text>',
        f'<text x="42" y="110" font-family="{SANS}" font-size="12" fill="{p["muted"]}">共 {total} 次提交 · 最长连续 {longest} 天</text>',
    ]
    block1 = weeks[:27]
    block2 = weeks[27:53]
    # 上段 27 周铺满正文宽度（42 → 348），下段沿用同一步距，末列自然差一周
    cell = 8.5
    left, right = 42, 348
    step = (right - left - cell) / 26
    parts.append(records_cells(t, block1, left, 130, step, cell, 2.2, 27))
    parts.append(records_cells(t, block2, left, 221, step, cell, 2.2, 26))
    parts.append(f'<text x="42" y="318" font-family="{SANS}" font-size="11" fill="{p["muted"]}">少</text>')
    for i, fill in enumerate(p["rec"]):
        parts.append(f'<rect x="{62 + i * 12}" y="309" width="9" height="9" rx="2.2" fill="{fill}"/>')
    parts.append(f'<text x="{62 + 5 * 12 + 2}" y="318" font-family="{SANS}" font-size="11" fill="{p["muted"]}">多</text>')
    parts.append(
        f'<text x="348" y="318" text-anchor="end" font-family="{MONO}" font-size="10" fill="{p["muted"]}">{escape(str(data.get("range") or ""))}</text>'
    )
    alt = f"提交记录：近一年共 {total} 次提交，最长连续 {longest} 天，颜色越深提交越频繁。"
    return svg_doc(w, h, alt, card_defs(t) + "\n  " + "\n  ".join(parts))


def records_documents(data: dict) -> dict[str, str]:
    out: dict[str, str] = {}
    for t in ("light", "dark"):
        out[f"assets/records-desktop-{t}.svg"] = records_desktop(t, data)
        out[f"assets/records-mobile-{t}.svg"] = records_mobile(t, data)
    return out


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
        kicker(t, 74, 62, "04 · 联系"),
        f'<text x="74" y="104" font-family="{SANS}" font-size="28" font-weight="700" letter-spacing="-.3" fill="{p["ink"]}">联系</text>',
        f'<text x="74" y="140" font-family="{SANS}" font-size="13.8" fill="{p["body"]}">聊架构取舍、技术选型，或把一件事从设备做到智能体——写信即可。</text>',
        f'<text x="74" y="180" font-family="{MONO}" font-size="21" font-weight="700" fill="{p["accent"]}">qiwei0727@gmail.com</text>',
        f'<text x="946" y="212" text-anchor="end" font-family="{SANS}" font-size="11.2" fill="{p["muted"]}">封面与卡片均为手写 SVG · 题头日期每日自动更新</text>',
    ])
    return svg_doc(w, h, "联系：聊架构取舍、技术选型，或把一件事从设备做到智能体——写信即可。qiwei0727@gmail.com", card_defs(t) + "\n  " + body)


def contact_mobile(t: str) -> str:
    p = PALETTES[t]
    w, h = 390, 302
    body = "\n  ".join([
        mat_frame(t, w, h, 24),
        sheet(t, 20, 22, 350, 236, 16),
        tape(t, 92, 13, 92, 22, -3),
        kicker(t, 42, 52, "04 · 联系"),
        f'<text x="42" y="90" font-family="{SANS}" font-size="25" font-weight="700" letter-spacing="-.3" fill="{p["ink"]}">联系</text>',
        f'<g font-family="{SANS}" font-size="12.6" fill="{p["body"]}">'
        f'<text x="42" y="122">聊架构取舍、技术选型，或把一件事</text>'
        f'<text x="42" y="142">从设备做到智能体——写信即可。</text></g>',
        f'<text x="42" y="180" font-family="{MONO}" font-size="16.5" font-weight="700" fill="{p["accent"]}">qiwei0727@gmail.com</text>',
        f'<g font-family="{SANS}" font-size="10.8" fill="{p["muted"]}">'
        f'<text x="42" y="214">封面与卡片均为手写 SVG</text>'
        f'<text x="42" y="232">题头日期每日自动更新</text></g>',
    ])
    return svg_doc(w, h, "联系：聊架构取舍、技术选型，或把一件事从设备做到智能体——写信即可。qiwei0727@gmail.com", card_defs(t) + "\n  " + body)


# --------------------------------------------------------------------------- #
# 入口
# --------------------------------------------------------------------------- #
def build_all() -> dict[str, str]:
    outputs: dict[str, str] = {}
    records = default_records_data()
    for t in ("light", "dark"):
        outputs[f"assets/cover-desktop-{t}.svg"] = cover_desktop(t)
        outputs[f"assets/cover-mobile-{t}.svg"] = cover_mobile(t)
        outputs[f"assets/poem-desktop-{t}.svg"] = poem_desktop(t)
        outputs[f"assets/poem-mobile-{t}.svg"] = poem_mobile(t)
        outputs[f"assets/toolkit-desktop-{t}.svg"] = toolkit_desktop(t)
        outputs[f"assets/toolkit-mobile-{t}.svg"] = toolkit_mobile(t)
        outputs[f"assets/records-desktop-{t}.svg"] = records_desktop(t, records)
        outputs[f"assets/records-mobile-{t}.svg"] = records_mobile(t, records)
        outputs[f"assets/contact-desktop-{t}.svg"] = contact_desktop(t)
        outputs[f"assets/contact-mobile-{t}.svg"] = contact_mobile(t)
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
