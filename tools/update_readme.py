#!/usr/bin/env python3
"""
根据 posts/ 下的全部文章，自动生成干净、专业的公开 GitHub 仓库首页 README.md：
- 顶部提供独立博客在线阅读入口与 RSS 链接
- 按专栏自动列出全部文章目录（支持 GitHub 直接带图阅读 + 独立网页版阅读）
- 不暴露本机私人路径或未公开的内部目录死链

用法：
  python tools/update_readme.py
"""

from __future__ import annotations

import hashlib
import pathlib
import re
import sys
from datetime import datetime
from urllib.parse import quote

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BLOG_ROOT = pathlib.Path(__file__).resolve().parent.parent
POSTS_DIR = BLOG_ROOT / "posts"
README_PATH = BLOG_ROOT / "README.md"

SITE_HOME_URL = "https://hy-elc.github.io/linux-kernel_learning/"
SITE_BASE_URL = "https://hy-elc.github.io/linux-kernel_learning"


def parse_category(folder_name: str) -> tuple[str, str]:
    m = re.match(r"^(\d+)[_-](.+)$", folder_name)
    if m:
        return m.group(1), m.group(2).strip()
    short_hash = hashlib.sha1(folder_name.encode("utf-8")).hexdigest()[:6]
    return short_hash, folder_name.strip()


def make_slug(cat_id: str, md_path: pathlib.Path, used_slugs: set[str]) -> str:
    stem = md_path.stem
    m = re.match(r"^(\d+)[_-]", stem)
    if m:
        candidate = f"{cat_id}-{m.group(1)}"
    else:
        short_hash = hashlib.sha1(md_path.as_posix().encode("utf-8")).hexdigest()[:8]
        candidate = f"{cat_id}-{short_hash}"

    if candidate in used_slugs:
        short_hash = hashlib.sha1(stem.encode("utf-8")).hexdigest()[:6]
        candidate = f"{candidate}-{short_hash}"
    used_slugs.add(candidate)
    return candidate


def collect_posts() -> tuple[list[dict], list[tuple[str, str]]]:
    categories: list[tuple[str, str]] = []
    if POSTS_DIR.exists():
        for d in sorted(POSTS_DIR.iterdir()):
            if d.is_dir():
                categories.append(parse_category(d.name))

    used_slugs: set[str] = set()
    posts: list[dict] = []

    for md in sorted(POSTS_DIR.rglob("*.md")):
        raw = md.read_text(encoding="utf-8")
        cat_folder = md.parent.name if md.parent != POSTS_DIR else "00_未分类"
        cat_id, cat_name = parse_category(cat_folder)
        slug = make_slug(cat_id, md, used_slugs)

        h1 = re.search(r"^#\s+(.+)$", raw, flags=re.M)
        title = h1.group(1).strip() if h1 else md.stem

        date_m = re.search(r"^>\s*记录时间[：:]\s*(\d{4}-\d{2}-\d{2})", raw, flags=re.M)
        pub_date = (
            date_m.group(1)
            if date_m
            else datetime.fromtimestamp(md.stat().st_mtime).strftime("%Y-%m-%d")
        )

        rel_posix = md.relative_to(BLOG_ROOT).as_posix()
        github_rel_url = "/".join(quote(part) for part in rel_posix.split("/"))

        posts.append(
            {
                "cat_id": cat_id,
                "cat_name": cat_name,
                "slug": slug,
                "title": title,
                "date": pub_date,
                "github_url": github_rel_url,
                "web_url": f"{SITE_BASE_URL}/posts/{slug}/",
            }
        )

    posts.sort(key=lambda x: (x["date"], x["slug"]), reverse=True)
    return posts, categories


def render_readme(posts: list[dict], categories: list[tuple[str, str]]) -> str:
    lines: list[str] = [
        "# 嵌入式 Linux、操作系统内核与端侧 AI 实战笔记",
        "",
        "记录学习与工程实践中的一手笔记、底层原理拆解、极简白底架构图与真实踩坑复盘。",
        "",
        f"- **在线博客网页阅读**：[{SITE_HOME_URL}]({SITE_HOME_URL})",
        f"- **RSS 订阅**：[{SITE_BASE_URL}/rss.xml]({SITE_BASE_URL}/rss.xml)",
        "- **阅读方式**：下方文章均支持 **GitHub 仓库内直接带图阅读** 或点击右侧链接跳转 **独立网页版**。",
        "",
        "---",
        "",
        "## 最新文章",
        "",
        "| 日期 | 专栏 | 文章标题（GitHub 直读） | 网页版 |",
        "| :--- | :--- | :--- | :--- |",
    ]

    for p in posts:
        lines.append(
            f"| {p['date']} | {p['cat_name']} | [{p['title']}]({p['github_url']}) | [网页阅读]({p['web_url']}) |"
        )

    lines.extend(["", "---", "", "## 专栏目录", ""])

    posts_by_cat: dict[str, list[dict]] = {}
    for p in posts:
        posts_by_cat.setdefault(p["cat_id"], []).append(p)

    for cat_id, cat_name in categories:
        cat_posts = sorted(posts_by_cat.get(cat_id, []), key=lambda x: x["slug"])
        lines.append(f"### {cat_id}. {cat_name}")
        lines.append("")
        if not cat_posts:
            lines.append("- *持续整理中……*")
        else:
            for p in cat_posts:
                lines.append(
                    f"- [{p['title']}]({p['github_url']})（{p['date']} · [网页版]({p['web_url']})）"
                )
        lines.append("")

    lines.extend(
        [
            "---",
            "",
            "## 仓库结构",
            "",
            "```text",
            "├── posts/              # 按专栏归档的 Markdown 技术文章（支持 GitHub 直接带图阅读）",
            "├── assets/             # 纯白底极简原理图源码（.html）与 2x 超清成品（.png）",
            "├── site/               # Astro 极简静态博客站点源码",
            "├── tools/              # 本地去 AI 味校验、站点同步、配图渲染与 README 目录生成脚本",
            "├── templates/          # 文章模板与纯白底出图模板",
            "└── .github/workflows/  # GitHub Actions 自动质检与 GitHub Pages 部署流水线",
            "```",
            "",
            "---",
            "",
            "如果这些实战笔记和原理图对你有帮助，欢迎点个 **Star** 收藏或提 Issue 交流。",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    posts, categories = collect_posts()
    content = render_readme(posts, categories)
    README_PATH.write_text(content, encoding="utf-8")
    print(f"已更新 README.md：共收录 {len(posts)} 篇文章，{len(categories)} 个专栏。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
