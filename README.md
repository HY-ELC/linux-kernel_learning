# 嵌入式 Linux、操作系统内核与端侧 AI 实战笔记

记录学习与工程实践中的一手笔记、底层原理拆解、极简白底架构图与真实踩坑复盘。

- **在线博客网页阅读**：[https://hy-elc.github.io/linux-kernel_learning/](https://hy-elc.github.io/linux-kernel_learning/)
- **RSS 订阅**：[https://hy-elc.github.io/linux-kernel_learning/rss.xml](https://hy-elc.github.io/linux-kernel_learning/rss.xml)
- **阅读方式**：下方文章均支持 **GitHub 仓库内直接带图阅读** 或点击右侧链接跳转 **独立网页版**。

---

## 最新文章

| 日期 | 专栏 | 文章标题（GitHub 直读） | 网页版 |
| :--- | :--- | :--- | :--- |
| 2026-12-20 | AI工程与工具链 | [华为码道等闲置 AI 额度接入 Orca：自动切换与防封实战](posts/06_AI%E5%B7%A5%E7%A8%8B%E4%B8%8E%E5%B7%A5%E5%85%B7%E9%93%BE/01_%E5%8D%8E%E4%B8%BA%E7%A0%81%E9%81%93%E7%AD%89%E9%97%B2%E7%BD%AEAI%E9%A2%9D%E5%BA%A6%E6%8E%A5%E5%85%A5Orca%E5%AE%9E%E6%88%98%E4%B8%8E%E9%98%B2%E5%B0%81%E6%8C%87%E5%8D%97.md) | [网页阅读](https://hy-elc.github.io/linux-kernel_learning/posts/06-01/) |
| 2026-12-19 | x86底层内核 | [从零实现 x86 32 位分页机制：原理梳理与踩坑记录](posts/01_x86%E5%BA%95%E5%B1%82%E5%86%85%E6%A0%B8/01_x86_32%E4%BD%8D%E5%88%86%E9%A1%B5%E6%9C%BA%E5%88%B6%E5%AE%9E%E7%8E%B0%E4%B8%8E%E8%B8%A9%E5%9D%91%E8%AE%B0%E5%BD%95.md) | [网页阅读](https://hy-elc.github.io/linux-kernel_learning/posts/01-01/) |

---

## 专栏目录

### 01. x86底层内核

- [从零实现 x86 32 位分页机制：原理梳理与踩坑记录](posts/01_x86%E5%BA%95%E5%B1%82%E5%86%85%E6%A0%B8/01_x86_32%E4%BD%8D%E5%88%86%E9%A1%B5%E6%9C%BA%E5%88%B6%E5%AE%9E%E7%8E%B0%E4%B8%8E%E8%B8%A9%E5%9D%91%E8%AE%B0%E5%BD%95.md)（2026-12-19 · [网页版](https://hy-elc.github.io/linux-kernel_learning/posts/01-01/)）

### 02. 现代C++

- *持续整理中……*

### 03. Linux应用与驱动

- *持续整理中……*

### 04. RK3588端侧AI

- *持续整理中……*

### 05. 算法与手撕

- *持续整理中……*

### 06. AI工程与工具链

- [华为码道等闲置 AI 额度接入 Orca：自动切换与防封实战](posts/06_AI%E5%B7%A5%E7%A8%8B%E4%B8%8E%E5%B7%A5%E5%85%B7%E9%93%BE/01_%E5%8D%8E%E4%B8%BA%E7%A0%81%E9%81%93%E7%AD%89%E9%97%B2%E7%BD%AEAI%E9%A2%9D%E5%BA%A6%E6%8E%A5%E5%85%A5Orca%E5%AE%9E%E6%88%98%E4%B8%8E%E9%98%B2%E5%B0%81%E6%8C%87%E5%8D%97.md)（2026-12-20 · [网页版](https://hy-elc.github.io/linux-kernel_learning/posts/06-01/)）

---

## 仓库结构

```text
├── posts/              # 按专栏归档的 Markdown 技术文章（支持 GitHub 直接带图阅读）
├── assets/             # 纯白底极简原理图源码（.html）与 2x 超清成品（.png）
├── site/               # Astro 极简静态博客站点源码
├── tools/              # 本地去 AI 味校验、站点同步、配图渲染与 README 目录生成脚本
├── templates/          # 文章模板与纯白底出图模板
└── .github/workflows/  # GitHub Actions 自动质检与 GitHub Pages 部署流水线
```

---

如果这些实战笔记和原理图对你有帮助，欢迎点个 **Star** 收藏或提 Issue 交流。
