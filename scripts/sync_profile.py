#!/usr/bin/env python3
"""刷新封面日期与起始年，并从公开贡献日历重绘「提交记录」卡片。"""
from __future__ import annotations

import json
import re
import sys
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "scripts" / "profile_config.json"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_visuals as bv  # noqa: E402

COVER_FILES = (
    "cover-desktop-light.svg",
    "cover-desktop-dark.svg",
    "cover-mobile-light.svg",
    "cover-mobile-dark.svg",
)
WEEKDAYS = "一二三四五六日"


def today_label() -> str:
    try:
        from zoneinfo import ZoneInfo

        now = datetime.now(ZoneInfo("Asia/Shanghai"))
    except Exception:
        now = datetime.now()
    return f"{now:%Y.%m.%d} 周{WEEKDAYS[now.weekday()]}"


def update_svg(path: Path, values: dict[str, str]) -> bool:
    """替换 SVG 中带 id 的 text / tspan 内容，保留原有字号、位置与样式。"""
    text = path.read_text(encoding="utf-8")
    updated = text
    for element_id, value in values.items():
        pattern = re.compile(
            r'<(?P<tag>text|tspan) id="%s"(?P<attrs>[^>]*)>(?P<body>.*?)</(?P=tag)>'
            % re.escape(element_id),
            re.S,
        )
        if not pattern.search(updated):
            raise SystemExit(f'{path.name}: missing <text|tspan id="{element_id}">')
        updated = pattern.sub(
            lambda m: f'<{m.group("tag")} id="{element_id}"{m.group("attrs")}>'
            f"{escape(value)}</{m.group('tag')}>",
            updated,
            count=1,
        )
    if updated == text:
        return False
    path.write_text(updated, encoding="utf-8")
    return True


def fetch_contributions(username: str) -> dict:
    """抓取公开贡献日历并整理为 53 周矩阵；失败时抛出异常，由调用方保留旧卡。"""
    url = f"https://github.com/users/{username}/contributions"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/124 Safari/537.36",
            "Accept": "text/html",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        html = resp.read().decode("utf-8", errors="ignore")

    counts: dict[str, int] = {}
    for tip_id, inner in re.findall(r'<tool-tip\b[^>]*\bfor="([^"]+)"[^>]*>([^<]*)</tool-tip>', html):
        m = re.search(r"(\d[\d,]*)\s+contribution", inner)
        counts[tip_id] = int(m.group(1).replace(",", "")) if m else 0

    cells: dict[str, tuple[int, int]] = {}
    for tag in re.findall(r"<td\b[^>]*>", html):
        date_m = re.search(r'data-date="(\d{4}-\d{2}-\d{2})"', tag)
        level_m = re.search(r'data-level="(\d)"', tag)
        id_m = re.search(r'id="([^"]+)"', tag)
        if not date_m or not level_m:
            continue
        cell_id = id_m.group(1) if id_m else ""
        cells[date_m.group(1)] = (int(level_m.group(1)), counts.get(cell_id, 0))
    if len(cells) < 300:
        raise RuntimeError(f"contribution calendar too small: {len(cells)}")

    dates = sorted(cells)
    start = datetime.strptime(dates[0], "%Y-%m-%d").date()
    end = datetime.strptime(dates[-1], "%Y-%m-%d").date()
    weeks: list[list[int | None]] = [[None] * 7 for _ in range(53)]
    for ds in dates:
        d = datetime.strptime(ds, "%Y-%m-%d").date()
        offset = (d - start).days
        wi, di = divmod(offset, 7)
        if 0 <= wi < 53:
            weeks[wi][di] = cells[ds][0]

    total = sum(c[1] for c in cells.values())
    longest = streak = prev = 0
    for ds in dates:
        d = datetime.strptime(ds, "%Y-%m-%d").date()
        if cells[ds][1] > 0:
            streak = streak + 1 if prev and (d - prev).days == 1 else 1
            longest = max(longest, streak)
            prev = d
        else:
            streak = 0
            prev = None

    marks: list[list] = []
    prev_month = None
    for wi in range(53):
        day = start + timedelta(days=wi * 7)
        if day > end:
            break
        if day.month != prev_month:
            marks.append([wi, f"{day.month}月"])
            prev_month = day.month
    return {
        "weeks": weeks,
        "total": total,
        "longest": longest,
        "month_marks": marks,
        "range": f"{start:%Y.%m} — {end:%Y.%m}",
    }


def main() -> None:
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    username = cfg.get("username") or "oliverbuddy"
    changes: list[str] = []

    cover_values = {
        "v-since": str(cfg.get("career_start") or "") or "—",
        "v-today": today_label(),
    }
    for name in COVER_FILES:
        if update_svg(ROOT / "assets" / name, cover_values):
            changes.append(f"assets/{name}")

    try:
        data = fetch_contributions(username)
        for rel, content in bv.records_documents(data).items():
            path = ROOT / rel
            if not path.exists() or path.read_text(encoding="utf-8") != content:
                path.write_text(content, encoding="utf-8")
                changes.append(rel)
        print(f"records: {data['total']} contributions, longest streak {data['longest']}d, {data['range']}")
    except Exception as exc:  # 保留上一版记录卡，不阻断日期同步
        print(f"records fetch skipped: {exc}", file=sys.stderr)

    if changes:
        print("updated: " + ", ".join(changes))
    else:
        print("everything already up to date")
    print(f"since {cover_values['v-since']}, today {cover_values['v-today']}")


if __name__ == "__main__":
    main()
