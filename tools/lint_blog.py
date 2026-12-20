#!/usr/bin/env python3
"""
博客去 AI 味、格式规范与图文一致性硬检查脚本。

用法：
  python tools/lint_blog.py              # 检查 posts/ 下全部文章（默认模式）
  python tools/lint_blog.py --strict     # 严格模式（警告也视为失败，用于 CI 门禁）
  python tools/lint_blog.py <文件路径>    # 仅检查指定 Markdown 文件
"""

from __future__ import annotations

import argparse
import io
import pathlib
import re
import sys

# 确保 Windows 终端输出中文不乱码
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

BLOG_ROOT = pathlib.Path(__file__).resolve().parent.parent
POSTS_DIR = BLOG_ROOT / "posts"

# 禁用 AI 套话清单（对齐 templates/post_template.md 与 bots/blog_bots_config.md）
BANNED_BODY_PHRASES = [
    "综上所述",
    "总而言之",
    "值得注意的是",
    "显而易见",
    "赋能",
    "闭环",
    "降维打击",
    "保姆级",
    "一文彻底搞懂",
    "核心痛点",
    "让我们一起",
]

# 标题禁用营销词
BANNED_TITLE_PHRASES = [
    "保姆级",
    "一文看懂",
    "一文彻底搞懂",
    "深度剖析",
    "干货",
    "震撼",
    "全网最全",
]

# 建议字数区间（仅作提醒；超硬上限报 warning）
RECOMMENDED_MIN_CHARS = 500
RECOMMENDED_MAX_CHARS = 2600


def strip_code_and_comments(text: str) -> str:
    """移除 fenced code block、行内代码与 HTML 注释，避免误报代码或模板注释里的词。"""
    no_comments = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    no_fenced = re.sub(r"```.*?```", "", no_comments, flags=re.S)
    no_inline = re.sub(r"`[^`\n]+`", "", no_fenced)
    return no_inline


def lint_file(md_path: pathlib.Path) -> tuple[list[str], list[str], dict]:
    errors: list[str] = []
    warnings: list[str] = []

    raw = md_path.read_text(encoding="utf-8")
    rel = md_path.relative_to(BLOG_ROOT).as_posix()

    # 1. 检查是否残留模板自检注释
    if "【发布前自检" in raw:
        errors.append(f"[模板残留] {rel}: 未删除模板底部的【发布前自检】注释块")

    # 2. 检查一级标题
    h1_match = re.search(r"^#\s+(.+)$", raw, flags=re.M)
    if not h1_match:
        errors.append(f"[缺少标题] {rel}: 必须包含一级标题（# 标题）")
        title = ""
    else:
        title = h1_match.group(1).strip()
        for bad in BANNED_TITLE_PHRASES:
            if bad in title:
                errors.append(f"[标题禁用词] {rel}: 标题包含营销词 '{bad}' -> {title}")

    # 3. 检查记录时间
    date_match = re.search(r"^>\s*记录时间[：:]\s*(\d{4}-\d{2}-\d{2})", raw, flags=re.M)
    if not date_match:
        errors.append(f"[缺少日期] {rel}: 缺少 '> 记录时间：YYYY-MM-DD' 元信息行")

    # 4. 扫描正文禁用 AI 套话（排除代码块与 HTML 注释）
    clean_text = strip_code_and_comments(raw)
    for phrase in BANNED_BODY_PHRASES:
        if phrase in clean_text:
            errors.append(f"[AI套话] {rel}: 正文出现禁用表达 '{phrase}'")

    # 5. 检查是否误用 LaTeX 块级公式（规范要求算式用纯文字或普通代码）
    if "$$" in clean_text:
        warnings.append(f"[LaTeX提醒] {rel}: 检测到 '$$'，规范建议使用纯文字或代码块表达算式")

    # 6. 检查纯中文正文长度（排除代码块）
    cn_chars = len(re.findall(r"[\u4e00-\u9fff]", clean_text))
    if cn_chars < RECOMMENDED_MIN_CHARS:
        warnings.append(f"[篇幅偏短] {rel}: 正文约 {cn_chars} 汉字（低于 {RECOMMENDED_MIN_CHARS} 字）")
    elif cn_chars > RECOMMENDED_MAX_CHARS:
        warnings.append(f"[篇幅偏长] {rel}: 正文约 {cn_chars} 汉字（超过 {RECOMMENDED_MAX_CHARS} 字，建议精简或拆分）")

    # 7. 检查 Markdown 本地图片路径是否存在且非空
    img_matches = re.findall(r"!\[([^\]]*)\]\(([^)]+)\)", raw)
    for alt, target in img_matches:
        target_clean = target.strip().split()[0]
        if target_clean.startswith(("http://", "https://", "data:")):
            continue
        img_path = (md_path.parent / target_clean).resolve()
        if not img_path.exists():
            errors.append(f"[图片缺失] {rel}: 引用的图片不存在 -> {target_clean}")
        elif img_path.stat().st_size == 0:
            errors.append(f"[空图片] {rel}: 引用的图片大小为 0 字节 -> {target_clean}")
        if not alt.strip():
            warnings.append(f"[缺少图注] {rel}: 图片 '{target_clean}' 建议填写 alt 说明文字")

    meta = {
        "file": rel,
        "title": title,
        "date": date_match.group(1) if date_match else "N/A",
        "cn_chars": cn_chars,
        "images": len(img_matches),
    }
    return errors, warnings, meta


def main() -> int:
    parser = argparse.ArgumentParser(description="检查博客 Markdown 规范、去 AI 味与图片完整性")
    parser.add_argument("files", nargs="*", help="指定要检查的 Markdown 文件路径（省略则扫描 posts/）")
    parser.add_argument("--strict", action="store_true", help="严格模式：出现 Warning 也返回非零退出码")
    args = parser.parse_args()

    if args.files:
        targets = [pathlib.Path(p).resolve() for p in args.files]
    else:
        targets = sorted(POSTS_DIR.rglob("*.md"))

    if not targets:
        print("未在 posts/ 下找到任何 Markdown 文章。")
        return 0

    all_errors: list[str] = []
    all_warnings: list[str] = []

    print(f"开始校验 {len(targets)} 篇博客文章...\n")
    for md in targets:
        errs, warns, meta = lint_file(md)
        all_errors.extend(errs)
        all_warnings.extend(warns)
        status = "PASS" if not errs else "FAIL"
        print(
            f"  [{status}] {meta['file']} | 日期: {meta['date']} | "
            f"正文: {meta['cn_chars']} 字 | 配图: {meta['images']} 张"
        )

    if all_warnings:
        print("\n--- 提醒 (Warnings) ---")
        for w in all_warnings:
            print(f"  ! {w}")

    if all_errors:
        print("\n--- 错误 (Errors) ---")
        for e in all_errors:
            print(f"  x {e}")
        print(f"\n校验未通过：{len(all_errors)} 个错误，{len(all_warnings)} 条提醒。")
        return 1

    if args.strict and all_warnings:
        print(f"\n严格模式校验未通过：{len(all_warnings)} 条提醒需处理。")
        return 1

    print(f"\n全部校验通过（0 错误，{len(all_warnings)} 条提醒）。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
