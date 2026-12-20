#!/usr/bin/env python3
"""
将 E:\\嵌入式Linux学习\\blog\\posts\\ 与 assets\\ 同步到 Astro 站点目录（site/），
不修改原始 Markdown 与图片，保持与 Orca 机器人协作流 100% 兼容。

环境变量：
  SITE_BASE   部署子路径前缀（默认 "/"；GitHub Project Pages 如 "/tech-blog/"）
"""

from __future__ import annotations

import hashlib
import json
import os
import pathlib
import re
import shutil
import sys
from datetime import datetime

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BLOG_ROOT = pathlib.Path(__file__).resolve().parent.parent
POSTS_DIR = BLOG_ROOT / "posts"
SITE_DIR = BLOG_ROOT / "site"
OUT_CONTENT_DIR = SITE_DIR / "src" / "content" / "blog"
OUT_ASSETS_DIR = SITE_DIR / "public" / "assets"


def normalize_base(raw_base: str) -> str:
    b = raw_base.strip()
    if not b or b == "/":
        return ""
    if not b.startswith("/"):
        b = "/" + b
    return b.rstrip("/")


def parse_category(folder_name: str) -> tuple[str, str]:
    """'01_x86底层内核' -> ('01', 'x86底层内核')"""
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


def extract_description(body: str) -> str:
    """提取第一段纯文字正文作为摘要（不超过 110 字符）。"""
    no_code = re.sub(r"```.*?```", "", body, flags=re.S)
    for block in re.split(r"\n\s*\n", no_code):
        text = block.strip()
        if not text:
            continue
        if text.startswith(("#", ">", "![", "|", "---", "```", "<!--", "- ", "* ", "1.")):
            continue
        clean = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
        clean = re.sub(r"`([^`]+)`", r"\1", clean)
        clean = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", clean)
        clean = re.sub(r"\s+", " ", clean).strip()
        if len(clean) >= 15:
            return clean[:110] + ("…" if len(clean) > 110 else "")
    return "嵌入式 Linux、内核与端侧 AI 工程实战笔记。"


def yaml_escape(val: str) -> str:
    return json.dumps(val, ensure_ascii=False)


def sync_post(md_path: pathlib.Path, base_prefix: str, used_slugs: set[str]) -> dict:
    raw = md_path.read_text(encoding="utf-8")
    cat_folder = md_path.parent.name if md_path.parent != POSTS_DIR else "00_未分类"
    cat_id, cat_name = parse_category(cat_folder)
    slug = make_slug(cat_id, md_path, used_slugs)

    # 提取标题、元信息并清洗正文顶部重复头部
    lines = raw.splitlines()
    title = md_path.stem
    pub_date = datetime.fromtimestamp(md_path.stat().st_mtime).strftime("%Y-%m-%d")
    env_info = ""
    project_info = ""

    body_lines: list[str] = []
    idx = 0

    # 跳过前导空行
    while idx < len(lines) and not lines[idx].strip():
        idx += 1

    # 提取首个 H1 作为标题
    if idx < len(lines) and lines[idx].startswith("# "):
        title = lines[idx][2:].strip()
        idx += 1

    # 跳过 H1 后的空行
    while idx < len(lines) and not lines[idx].strip():
        idx += 1

    # 提取紧跟 H1 的顶部元信息引用块（> 记录时间 / > 实验环境 / > 对应工程）
    meta_block_end = idx
    while meta_block_end < len(lines) and lines[meta_block_end].lstrip().startswith(">"):
        line_content = lines[meta_block_end].lstrip()[1:].strip()
        if m := re.match(r"记录时间[：:]\s*(\d{4}-\d{2}-\d{2})", line_content):
            pub_date = m.group(1)
        elif m := re.match(r"实验环境[：:]\s*(.+)", line_content):
            env_info = m.group(1).strip()
        elif m := re.match(r"对应工程[：:]\s*(.+)", line_content):
            project_info = m.group(1).strip()
        meta_block_end += 1

    idx = meta_block_end
    while idx < len(lines) and not lines[idx].strip():
        idx += 1

    body_lines = lines[idx:]
    body = "\n".join(body_lines)

    # 移除模板底部 HTML 自检注释（若残留）
    body = re.sub(r"<!--\s*【发布前自检.*?-->", "", body, flags=re.S).strip()
    # Shiki 语法高亮别名兼容（gas -> asm，不影响源 Markdown 文件）
    body = re.sub(r"^```gas\s*$", "```asm", body, flags=re.M)

    # 处理本地图片：复制到 site/public/assets/<cat_id>/ 并改写 URL 为纯 ASCII 路径
    copied_images = 0

    def replace_image(match: re.Match) -> str:
        nonlocal copied_images
        alt, target = match.group(1), match.group(2).strip()
        target_path = target.split()[0]
        if target_path.startswith(("http://", "https://", "data:", "/")):
            return match.group(0)

        src_file = (md_path.parent / target_path).resolve()
        if not src_file.exists():
            return match.group(0)

        dest_dir = OUT_ASSETS_DIR / cat_id
        dest_dir.mkdir(parents=True, exist_ok=True)
        # 若文件名含非 ASCII，用哈希保底防止编码问题；纯 ASCII 直接保留原名
        if src_file.name.isascii():
            dest_name = src_file.name
        else:
            ext = src_file.suffix or ".png"
            h = hashlib.sha1(src_file.name.encode("utf-8")).hexdigest()[:10]
            dest_name = f"img_{h}{ext}"

        shutil.copy2(src_file, dest_dir / dest_name)
        copied_images += 1
        public_url = f"{base_prefix}/assets/{cat_id}/{dest_name}"
        return f"![{alt}]({public_url})"

    body = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", replace_image, body)

    # 计算中文阅读字数与预计阅读时间
    plain = re.sub(r"```.*?```", "", body, flags=re.S)
    cn_chars = len(re.findall(r"[\u4e00-\u9fff]", plain))
    read_minutes = max(1, round(cn_chars / 400))
    description = extract_description(body)

    frontmatter_lines = [
        "---",
        f"title: {yaml_escape(title)}",
        f"pubDate: {yaml_escape(pub_date)}",
        f"category: {yaml_escape(cat_name)}",
        f"categoryOrder: {yaml_escape(cat_id)}",
        f"description: {yaml_escape(description)}",
        f"wordCount: {cn_chars}",
        f"readMinutes: {read_minutes}",
        f"sourcePath: {yaml_escape(md_path.relative_to(BLOG_ROOT).as_posix())}",
    ]
    if env_info:
        frontmatter_lines.append(f"env: {yaml_escape(env_info)}")
    if project_info:
        frontmatter_lines.append(f"project: {yaml_escape(project_info)}")
    frontmatter_lines.append("---")

    out_file = OUT_CONTENT_DIR / f"{slug}.md"
    out_file.write_text("\n".join(frontmatter_lines) + "\n\n" + body + "\n", encoding="utf-8")

    return {
        "slug": slug,
        "title": title,
        "category": cat_name,
        "pubDate": pub_date,
        "images": copied_images,
    }


def main() -> int:
    base_prefix = normalize_base(os.environ.get("SITE_BASE", "/"))

    # 清理并重建自动生成目录（只清理生成物，不碰源文件）
    if OUT_CONTENT_DIR.exists():
        shutil.rmtree(OUT_CONTENT_DIR)
    OUT_CONTENT_DIR.mkdir(parents=True, exist_ok=True)

    if OUT_ASSETS_DIR.exists():
        shutil.rmtree(OUT_ASSETS_DIR)
    OUT_ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    md_files = sorted(POSTS_DIR.rglob("*.md"))
    used_slugs: set[str] = set()
    synced = []

    for md in md_files:
        info = sync_post(md, base_prefix, used_slugs)
        synced.append(info)
        print(
            f"  [SYNC] {info['slug']} | {info['pubDate']} | [{info['category']}] "
            f"{info['title']} (图片 {info['images']} 张)"
        )

    print(f"\n同步完成：共 {len(synced)} 篇文章（SITE_BASE='{base_prefix or '/'}'）。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
