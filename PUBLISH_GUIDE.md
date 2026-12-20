# 博客本地校验、自动部署与多平台分发指南

> 本方案保留你现有的 `E:\嵌入式Linux学习\blog\` 写作与「博客一线」Orca 协作流（不改动 `posts/` 和 `assets/` 格式），只补齐**自动质检、免费独立站部署与多平台草稿箱分发**。

---

## 一、日常发文 4 步闭环

1. **成稿与出图**：按现有流程在 `posts\<专栏>\` 写 Markdown、在 `assets\<专栏>\` 生成 2x 白底 PNG。
2. **本地一键质检并刷新 GitHub 仓库首页目录**（也可让 `文档维护管家` 在终审前执行）：
   ```powershell
   python "E:\嵌入式Linux学习\blog\tools\lint_blog.py"
   python "E:\嵌入式Linux学习\blog\tools\update_readme.py"
   ```
   - `lint_blog.py` 自动扫描禁用 AI 套话、标题营销词、模板残留注释、日期格式、字数区间，以及文中引用的本地图片是否存在；
   - `update_readme.py` 自动把新文章同步写入仓库首页 `README.md` 目录（同时带 GitHub 直读链接与独立网页版链接）。
3. **本地预览站点效果**（可选）：
   ```powershell
   cd E:\嵌入式Linux学习\blog\site
   npm run dev
   # 浏览器打开 http://localhost:4321
   ```
4. **提交并推送到 GitHub**：
   ```powershell
   cd E:\嵌入式Linux学习\blog
   git add posts assets README.md
   git commit -m "post: 新增文章标题"
   git push
   ```
   - 推送后 GitHub Actions（`.github/workflows/blog-ci-cd.yml`）会自动跑 `lint_blog.py` → `sync_site.py` → `astro build` → 部署到 GitHub Pages（如采用 PR 审核流，提 PR 时会自动跑质检与构建，合并到 `main` 后正式上线）。

---

## 二、首次关联 GitHub 并开启 GitHub Pages（一次性配置）

本地 Git 仓库已在 `E:\嵌入式Linux学习\blog\` 初始化完成，`.gitignore` 已默认排除 `inbox/`、`bots/`、`references/`、`site/node_modules/`、`site/dist/`，**不会泄露个人提问草稿或内部机器人配置**。

1. 在 GitHub 上新建一个仓库（例如 `tech-blog`，或直接命名为 `<你的用户名>.github.io`）。
2. 在本机执行首次提交与推送：
   ```powershell
   cd E:\嵌入式Linux学习\blog
   git add .
   git commit -m "chore: 初始化博客自动化质检与 Astro 静态站点"
   git remote add origin https://github.com/<你的用户名>/<仓库名>.git
   git push -u origin main
   ```
3. 在 GitHub 仓库页面打开 **Settings → Pages**：
   - 将 **Source** 改为 **`GitHub Actions`**（保存即可，无需再建 `gh-pages` 分支）。
   - 等待 Actions 绿灯完成（通常约 30~60 秒），即可通过 `https://<你的用户名>.github.io/<仓库名>/`（或根域名）访问你的独立博客。

> **说明**：工作流会自动识别仓库是否为 `<用户名>.github.io` 并自动配置 `SITE_BASE` 与图片路径，无需手动改配置文件。

---

## 三、多平台「最后一公里」分发（安全、零成本、不托管 Cookie）

独立站上线后，每篇文章的配图都已拥有稳定公开的纯 ASCII URL，可直接同步到国内主流平台：

### 1. 知乎 / 掘金 / CSDN / 博客园（推荐 `Wechatsync`）
1. 在 Chrome / Edge 浏览器安装开源扩展 **[Wechatsync](https://github.com/wechatsync/Wechatsync)**（或在浏览器扩展商店搜索“文章同步助手”）。
2. 确保浏览器已正常登录你的知乎、掘金、CSDN 账号（仅用本地浏览器登录态，不向云端上传密码或 Cookie）。
3. 打开你已部署在 GitHub Pages 上的对应文章页面，点击浏览器右上角 `Wechatsync` 图标 → 勾选目标平台 → 点击 **“同步”**。
4. 插件会自动把正文和图片抓取并写入各平台**草稿箱**，核对标签与封面后手动点击发布即可。

### 2. 微信公众号（推荐 `doocs/md`）
1. 打开开源微信 Markdown 排版工具 **[doocs/md](https://md.doocs.org/)**（也支持本地 Docker 自托管，仓库：[doocs/md](https://github.com/doocs/md)）。
2. 将 `posts\<专栏>\` 的 Markdown 原文粘贴进去（图片可直接使用 GitHub Pages 已生成的公网地址，或在左侧拖拽上传）。
3. 选一个清爽极简主题，点击右上角 **“复制”**，粘贴到微信公众号后台草稿箱，手机微信预览无误后再发布。
4. *（未来进阶）* 如果后续发公众号频率很高且手头有固定公网 IP 的轻量云服务器，可再给 `文档维护管家` 挂载 [wenyan-mcp](https://github.com/caol64/wenyan-mcp) 实现命令行自动推送至微信草稿箱。
