#!/usr/bin/env python3
"""从 GitHub API 同步公开信息，回填封面、数据卡与作品卡。

只读取公开数据：
- 封面、数据卡里只替换带 id 的文本节点；
- 作品卡由 scripts/build_visuals.py 的版式函数按实时数据整卡重绘。
静态卡片（关于、技术栈、联系）由 build_visuals.py 生成，不在此改动。
"""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_visuals as bv  # noqa: E402

CONFIG = ROOT / "scripts" / "profile_config.json"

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


def clean(text) -> str:
    return " ".join(str(text or "").split())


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
        picked.sort(key=lambda r: (int(r.get("stargazers_count") or 0), str(r.get("pushed_at") or "")), reverse=True)
    else:
        picked.sort(key=lambda r: str(r.get("pushed_at") or ""), reverse=True)
    return picked[: int(cfg.get("max_projects", 3))]


def month(value) -> str:
    raw = str(value or "")
    return raw[:7].replace("-", ".") if len(raw) >= 7 else "—"


def today_label() -> str:
    try:
        from zoneinfo import ZoneInfo
        from datetime import datetime

        now = datetime.now(ZoneInfo("Asia/Shanghai"))
    except Exception:
        from datetime import datetime

        now = datetime.now()
    return f"{now:%Y.%m.%d} 周{WEEKDAYS[now.weekday()]}"


def compute_stats(user: dict, repos: list[dict]) -> dict:
    """按同一口径计算封面与数据卡共用的数字，避免两处不一致。"""
    login = str(user.get("login") or "")
    public = [
        r for r in repos
        if not r.get("private") and not r.get("fork") and not r.get("archived")
        and str(r.get("name", "")).lower() != login.lower()
    ]
    stars = sum(int(r.get("stargazers_count") or 0) for r in public)
    langs = {}
    for r in public:
        if r.get("language"):
            langs[r["language"]] = langs.get(r["language"], 0) + 1
    top = sorted(langs.items(), key=lambda kv: (-kv[1], kv[0]))
    lang = top[0][0] if top else "—"
    pushed = [str(r.get("pushed_at")) for r in public if r.get("pushed_at")]
    updated = max(pushed)[:10].replace("-", ".") if pushed else "—"
    return {
        "repos": len(public),
        "stars": stars,
        "followers": int(user.get("followers") or 0),
        "lang": lang,
        "updated": updated,
    }


def cover_ids(stats: dict, projects: list[dict], cfg: dict) -> dict[str, str]:
    """封面里要回填的文本：正在做的项目、主力语言、起始年份、最近更新、今天的日期。"""
    project = clean(projects[0].get("name")) if projects else "—"
    if len(project) > 18:
        project = project[:17].rstrip() + "…"
    lang = stats["lang"].upper()
    if len(lang) > 10:
        lang = lang[:10].rstrip() + "…"
    since = str(cfg.get("career_start") or "")
    if not since:
        since = "—"
    return {
        "v-building": project,
        "v-stack": lang,
        "v-since": since,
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


def works_data(projects: list[dict], cfg: dict) -> dict:
    """把 API 数据 + config 里的项目笔记拼成作品卡内容。"""
    if not projects:
        return bv.fallback_works_data(cfg)
    notes = {str(k).lower(): v for k, v in (cfg.get("project_notes") or {}).items()}
    repo = projects[0]
    name = clean(repo.get("name")) or "repository"
    raw = notes.get(name.lower())
    if isinstance(raw, str):
        note: dict = {"summary": raw}
    elif isinstance(raw, dict):
        note = raw
    else:
        note = {}

    alias = clean(note.get("alias"))
    highlights = []
    for item in note.get("highlights") or []:
        if isinstance(item, (list, tuple)) and len(item) >= 2:
            highlights.append((clean(item[0]), clean(item[1])))
        elif clean(item):
            highlights.append(("", clean(item)))

    tags: list[str] = []
    seen: set[str] = set()
    for tag in [*(note.get("stack") or []), repo.get("language"), *(repo.get("topics") or [])]:
        label = clean(tag)
        if label and label.lower() not in seen:
            seen.add(label.lower())
            tags.append(label)

    others = [clean(r.get("name")) for r in projects[1:] if clean(r.get("name"))]
    for extra_name in cfg.get("other_works") or []:
        label = clean(extra_name)
        if label and label.lower() not in {o.lower() for o in others}:
            others.append(label)

    return {
        "name": name,
        "alias": alias,
        "title": alias or name,
        "desc": clean(note.get("summary")) or clean(repo.get("description")) or "暂无描述",
        "highlights": highlights,
        "extra": clean(note.get("extra")),
        "stack": tags,
        "updated": month(repo.get("pushed_at")),
        "stars": int(repo.get("stargazers_count") or 0),
        "others": others,
    }


def main() -> None:
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    username = cfg.get("username") or "oliverbuddy"

    user = api_get(f"/users/{username}")
    repos = load_repos(username)
    projects = select_projects(repos, cfg)
    stats = compute_stats(user, repos)

    changes: list[str] = []

    for name in COVER_FILES:
        if update_svg(ROOT / "assets" / name, cover_ids(stats, projects, cfg)):
            changes.append(f"assets/{name}")

    for name in STATS_FILES:
        if update_svg(ROOT / "assets" / name, stats_ids(stats)):
            changes.append(f"assets/{name}")

    for rel, content in bv.works_documents(works_data(projects, cfg)).items():
        path = ROOT / rel
        if not path.exists() or path.read_text(encoding="utf-8") != content:
            path.write_text(content, encoding="utf-8")
            changes.append(rel)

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
