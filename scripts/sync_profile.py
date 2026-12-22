#!/usr/bin/env python3
"""刷新封面里的起始年份与当天日期；不访问网络，也不依赖任何仓库数据。"""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "scripts" / "profile_config.json"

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


def main() -> None:
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    values = {
        "v-since": str(cfg.get("career_start") or "") or "—",
        "v-today": today_label(),
    }
    changes: list[str] = []
    for name in COVER_FILES:
        if update_svg(ROOT / "assets" / name, values):
            changes.append(f"assets/{name}")
    if changes:
        print("updated: " + ", ".join(changes))
    else:
        print("status line already up to date")
    print(f"since {values['v-since']}, today {values['v-today']}")


if __name__ == "__main__":
    main()
