#!/usr/bin/env python3
"""从 GitHub API 同步公开仓库信息，重写 README 的项目与数据区块。

只读取公开数据，只改写 README 中被标记注释包裹的区块，便于工作流重复运行。
项目信息以 Markdown 文本输出，便于搜索引擎与读屏软件识别。
"""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
CONFIG = ROOT / "scripts" / "profile_config.json"

# 首屏主视觉的数据由脚本回填；桌面与手机共用同一组数值
HERO_FILES = (
    "hero-dark.svg",
    "hero-light.svg",
    "hero-mobile-dark.svg",
    "hero-mobile-light.svg",
)

PROJECT_START = "<!-- PROJECTS:START -->"
PROJECT_END = "<!-- PROJECTS:END -->"
STATS_START = "<!-- STATS:START -->"
STATS_END = "<!-- STATS:END -->"

API = "https://api.github.com"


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


def project_block(projects: list[dict], cfg: dict) -> str:
    """每个项目：编号与仓库名做标题，描述与编者按做正文，语言与时间做元信息。"""
    notes = {str(k).lower(): clean(v) for k, v in (cfg.get("project_notes") or {}).items()}
    if projects:
        blocks = []
        for index, repo in enumerate(projects, start=1):
            name = clean(repo.get("name")) or "repository"
            url = str(repo.get("html_url") or "")
            desc = clean(repo.get("description")) or "无描述"
            note = notes.get(name.lower(), "")
            tags: list[str] = []
            seen: set[str] = set()
            for tag in [repo.get("language"), *(repo.get("topics") or [])]:
                label = clean(tag)
                if label and label.lower() not in seen:
                    seen.add(label.lower())
                    tags.append(f"`{label}`")
            meta = []
            if tags:
                meta.append(" ".join(tags[:3]))
            meta.append(f"更新于 {month(repo.get('pushed_at'))}")
            stars = int(repo.get("stargazers_count") or 0)
            if stars:
                meta.append(f"★ {stars}")
            lines = [f"### {index:02d} · [{name}]({url})", desc]
            if note:
                lines.append(note)
            lines.append(" · ".join(meta))
            blocks.append("\n\n".join(lines))
        body = "\n\n".join(blocks)
    else:
        body = "_暂无符合筛选规则的公开仓库。_"

    username = cfg.get("username") or "oliverbuddy"
    note = (
        f"<sub>公开仓库每日由 GitHub API 同步 · "
        f'<a href="https://github.com/{username}/{username}/blob/main/scripts/profile_config.json">筛选规则</a>'
        f' · <a href="https://github.com/{username}?tab=repositories">全部仓库 →</a></sub>'
    )
    return body + "\n\n" + note


def compute_stats(user: dict, repos: list[dict]) -> dict:
    """按同一口径计算首屏与数据区共用的数字，避免两处不一致。"""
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


def hero_values(stats: dict, projects: list[dict]) -> dict[str, str]:
    """首屏右栏：正在做的项目、主要语言、起始年份。

    项目名超长时截断，保证手机端三栏不会互相挤压。
    """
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
    }


def update_hero(path: Path, values: dict[str, str]) -> bool:
    """替换 SVG 中带 id 的 text / tspan 内容，保留原有字号、位置与动画。"""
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
    """数据账本：数字与首屏右栏分工，不重复计数。"""
    ledger = "\n".join(
        [
            "```",
            f"REPOS      {stats['repos']:02d}",
            f"STARS      {stats['stars']:02d}",
            f"FOLLOWERS  {stats['followers']:02d}",
            f"UPDATED    {stats['updated']}",
            "```",
        ]
    )
    return ledger + "\n\n<sub>数字每日 11:17 由 GitHub API 自动同步，不含本主页仓库。</sub>"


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
    values = hero_values(stats, projects)
    for name in HERO_FILES:
        if update_hero(ROOT / "assets" / name, values):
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
