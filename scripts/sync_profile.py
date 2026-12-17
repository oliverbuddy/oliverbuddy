#!/usr/bin/env python3
"""从 GitHub API 同步公开仓库信息，回填 README 与视觉资产里的动态部分。

只读取公开数据：
- README 里只改写 `<!-- PROJECTS -->`、`<!-- STATS -->` 标记包裹的区块；
- SVG 里只替换带 id 的文本节点，不改几何与样式。
视觉资产本身由 scripts/build_visuals.py 生成。
"""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from collections import Counter
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
CONFIG = ROOT / "scripts" / "profile_config.json"
PILLS = ROOT / "assets" / "pills"

# 封面与数据卡里由脚本回填的文本节点所在文件
COVER_FILES = (
    "cover-desktop-light.svg",
    "cover-desktop-dark.svg",
    "cover-mobile-light.svg",
    "cover-mobile-dark.svg",
)
STATS_FILES = (
    "stats-desktop-light.svg",
    "stats-desktop-dark.svg",
    "stats-mobile-light.svg",
    "stats-mobile-dark.svg",
)

PROJECT_START = "<!-- PROJECTS:START -->"
PROJECT_END = "<!-- PROJECTS:END -->"
STATS_START = "<!-- STATS:START -->"
STATS_END = "<!-- STATS:END -->"

API = "https://api.github.com"
WEEKDAYS = "一二三四五六日"


def api_get(path: str) -> dict | list:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "oliverbuddy-profile-sync",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(API + path, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        print(f"API {path} -> HTTP {exc.code}", file=sys.stderr)
        raise SystemExit(1)
    except Exception as exc:  # 网络错误统一失败退出，避免写入半成品
        print(f"API {path} -> {exc}", file=sys.stderr)
        raise SystemExit(1)


def load_repos(username: str) -> list[dict]:
    repos: list[dict] = []
    for page in range(1, 6):
        batch = api_get(f"/users/{username}/repos?per_page=100&type=owner&page={page}")
        if not isinstance(batch, list) or not batch:
            break
        repos.extend(batch)
        if len(batch) < 100:
            break
    return repos


def select_projects(repos: list[dict], cfg: dict) -> list[dict]:
    rules = cfg.get("filters") or {}
    blocked = {str(name).lower() for name in cfg.get("exclude_repos") or []}
    picked = []
    for repo in repos:
        name = str(repo.get("name") or "")
        if repo.get("private"):
            continue
        if rules.get("exclude_forks", True) and repo.get("fork"):
            continue
        if rules.get("exclude_archived", True) and repo.get("archived"):
            continue
        if rules.get("exclude_empty_repos", True) and int(repo.get("size") or 0) <= 0:
            continue
        if rules.get("exclude_profile_repo", True) and name.lower() == str(cfg.get("username", "")).lower():
            continue
        if rules.get("exclude_without_description", True) and not str(repo.get("description") or "").strip():
            continue
        if rules.get("require_topics", False) and not repo.get("topics"):
            continue
        if name.lower() in blocked:
            continue
        picked.append(repo)

    sort_key = cfg.get("sort", "pushed_at")
    if sort_key == "stars":
        picked.sort(key=lambda r: (int(r.get("stargazers_count") or 0), str(r.get("pushed_at") or "")),
                    reverse=True)
    else:
        picked.sort(key=lambda r: str(r.get("pushed_at") or ""), reverse=True)
    return picked[: int(cfg.get("max_projects", 3))]


def clean(text) -> str:
    return " ".join(str(text or "").split())


def month(value) -> str:
    raw = str(value or "")
    return raw[:7].replace("-", ".") if len(raw) >= 7 else "—"


def today_label() -> str:
    try:
        from zoneinfo import ZoneInfo

        now = datetime.now(ZoneInfo("Asia/Shanghai"))
    except Exception:
        now = datetime.now()
    return f"{now:%Y.%m.%d} 周{WEEKDAYS[now.weekday()]}"


def pill(label: str) -> str:
    """有对应贴纸就用贴纸，没有就退回行内代码，保证降级也可读。"""
    slug = re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-")
    if "c++" in label.lower():
        slug = "cpp"
    if (PILLS / f"{slug}.svg").exists():
        return f'<img src="assets/pills/{slug}.svg" alt="{escape(label)}" height="24">'
    return f"`{label}`"


def project_block(projects: list[dict], cfg: dict) -> str:
    """项目条目：仓库名做标题；说明、亮点、贴纸与链接来自 API + config 编者按。"""
    notes = {str(k).lower(): v for k, v in (cfg.get("project_notes") or {}).items()}
    if projects:
        blocks = []
        for index, repo in enumerate(projects, start=1):
            name = clean(repo.get("name")) or "repository"
            url = str(repo.get("html_url") or "")
            raw_note = notes.get(name.lower())
            if isinstance(raw_note, str):
                note: dict = {"summary": raw_note}
            elif isinstance(raw_note, dict):
                note = raw_note
            else:
                note = {}

            alias = clean(note.get("alias"))
            desc = clean(note.get("summary")) or clean(repo.get("description")) or "暂无描述"
            head = f"### {index:02d} · [{name}]({url})" + (f" · {alias}" if alias else "")
            parts = [head, desc]

            bullets = []
            for item in note.get("highlights") or []:
                if isinstance(item, (list, tuple)) and len(item) >= 2:
                    bullets.append(f"- **{clean(item[0])}**：{clean(item[1])}")
                elif clean(item):
                    bullets.append(f"- {clean(item)}")
            if bullets:
                parts.append("\n".join(bullets))

            extra = clean(note.get("extra"))
            if extra:
                parts.append(f"<sub>{extra}</sub>")

            tags: list[str] = []
            seen: set[str] = set()
            for tag in [*(note.get("stack") or []), repo.get("language"), *(repo.get("topics") or [])]:
                label = clean(tag)
                if label and label.lower() not in seen:
                    seen.add(label.lower())
                    tags.append(label)

            meta = []
            if tags:
                meta.append(" ".join(pill(t) for t in tags))
            meta.append(f"更新于 {month(repo.get('pushed_at'))}")
            stars = int(repo.get("stargazers_count") or 0)
            if stars:
                meta.append(f"★ {stars}")
            parts.append(" · ".join(meta))
            links = []
            for link in note.get("links") or []:
                if isinstance(link, (list, tuple)) and len(link) >= 2:
                    links.append(f"[{clean(link[0])}]({link[1]})")
            if links:
                parts.append(" · ".join(links))
            blocks.append("\n\n".join(parts))
        body = "\n\n".join(blocks)
    else:
        body = "_暂无符合筛选规则的公开仓库。_"

    username = cfg.get("username") or "oliverbuddy"
    note_line = (
        f"<sub>公开仓库每日由 GitHub API 同步 · "
        f'<a href="https://github.com/{username}/{username}/blob/main/scripts/profile_config.json">筛选规则</a>'
        f' · <a href="https://github.com/{username}?tab=repositories">全部仓库 →</a></sub>'
    )
    return body + "\n\n" + note_line


def compute_stats(user: dict, repos: list[dict]) -> dict:
    """按同一口径计算封面与数据卡共用的数字，避免两处不一致。"""
    login = str(user.get("login") or "")
    public = [
        r for r in repos
        if not r.get("private") and not r.get("fork") and not r.get("archived")
        and str(r.get("name", "")).lower() != login.lower()
    ]
    stars = sum(int(r.get("stargazers_count") or 0) for r in public)
    langs = Counter(r.get("language") for r in public if r.get("language"))
    top = sorted(langs.items(), key=lambda kv: (-kv[1], kv[0]))
    lang = top[0][0] if top else "—"
    pushed = [str(r.get("pushed_at")) for r in public if r.get("pushed_at")]
    updated = max(pushed)[:10].replace("-", ".") if pushed else "—"
    return {
        "repos": len(public),
        "stars": stars,
        "followers": int(user.get("followers") or 0),
        "since": str(user.get("created_at") or "")[:4] or "—",
        "lang": lang,
        "updated": updated,
    }


def cover_ids(stats: dict, projects: list[dict]) -> dict[str, str]:
    """封面里要回填的文本：正在做的项目、主力语言、起始年份、最近更新、今天的日期。"""
    project = clean(projects[0].get("name")) if projects else "—"
    if len(project) > 18:
        project = project[:17].rstrip() + "…"
    lang = stats["lang"].upper()
    if len(lang) > 10:
        lang = lang[:10].rstrip() + "…"
    return {
        "v-building": project,
        "v-stack": lang,
        "v-since": stats["since"],
        "v-updated": stats["updated"],
        "v-today": today_label(),
    }


def stats_ids(stats: dict) -> dict[str, str]:
    return {
        "s-repos": f"{stats['repos']:02d}",
        "s-stars": f"{stats['stars']:02d}",
        "s-followers": f"{stats['followers']:02d}",
        "s-updated": stats["updated"],
    }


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


def stats_block(stats: dict) -> str:
    """数据卡的文字版脚注：图挂了或读屏时，数字仍然在正文里。"""
    return (
        f"<sub>{stats['repos']:02d} 个公开仓库 · {stats['followers']:02d} 位关注者 · "
        f"{stats['stars']:02d} Star · 更新于 {stats['updated']}。"
        f"每日 11:17 自动同步，不含本主页。</sub>"
    )


def replace_block(text: str, start: str, end: str, body: str) -> str:
    if start not in text or end not in text:
        raise SystemExit(f"README markers missing: {start} / {end}")
    head, rest = text.split(start, 1)
    _, tail = rest.split(end, 1)
    return f"{head}{start}\n{body.strip()}\n{end}{tail}"


def main() -> None:
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    username = cfg.get("username") or "oliverbuddy"
    text = README.read_text(encoding="utf-8")
    for marker in (PROJECT_START, PROJECT_END, STATS_START, STATS_END):
        if marker not in text:
            raise SystemExit(f"README marker missing: {marker}")

    user = api_get(f"/users/{username}")
    repos = load_repos(username)
    projects = select_projects(repos, cfg)
    stats = compute_stats(user, repos)

    updated = replace_block(text, PROJECT_START, PROJECT_END, project_block(projects, cfg))
    updated = replace_block(updated, STATS_START, STATS_END, stats_block(stats))

    changes: list[str] = []
    if updated != text:
        README.write_text(updated, encoding="utf-8")
        changes.append("README.md")

    cover = cover_ids(stats, projects)
    for name in COVER_FILES:
        if update_svg(ROOT / "assets" / name, cover):
            changes.append(f"assets/{name}")

    numbers = stats_ids(stats)
    for name in STATS_FILES:
        if update_svg(ROOT / "assets" / name, numbers):
            changes.append(f"assets/{name}")

    if changes:
        print("updated: " + ", ".join(changes))
    else:
        print("profile already up to date")
    print(
        f"stats: {stats['repos']} repo(s), {stats['stars']} star(s), "
        f"{stats['followers']} follower(s), main {stats['lang']}, updated {stats['updated']}"
    )


if __name__ == "__main__":
    main()
