# 华为码道等闲置 AI 额度接入 Orca：自动切换与防封实战

> 记录时间：2026-12-20  
> 实验环境：Windows + Orca + CodeArts CLI v26.12.5 + Python 3

## 1. 背景与整体思路

平时用 Orca 带几个机器人查资料、写文档，我手头有两份一直闲着的额度：华为云码道每天 00:00 刷新的 100~200 免费积分（当日不用就作废），以及 Windows 网页和桌面端独立的 Gemini Pro 额度。但 Orca 原生引擎列表没有华为码道，网页版 Gemini 又读写不了本地硬盘；全让主力 Antigravity Gemini 干洗网页、摘日志这类体力活，既费额度，多机器人并发猛刷还容易撞风控。

折腾了一圈，我没改 Orca 底层，而是用纯 Python 标准库写了本地 MCP 脚本（`server.py`），把三份额度按活儿轻重分了工，并在窗口底部加了实时余额状态栏：

| 额度池 | 负责什么活 | 怎么接进 Orca | 用完或限流怎么兜底 |
| :--- | :--- | :--- | :--- |
| **华为云码道** | 网页清洗、日志提取、长文初筛 | 官方 `codearts` CLI 包成 MCP 工具 | 遇 `积分不足` / `429` 当日熔断，切回自带 Antigravity |
| **Antigravity** | 读写本地工程、核心写稿、看图与终审 | Orca 原生主力引擎，串行错峰派单 | 接住码道回退任务；严审粗稿，返工最多 1 次 |
| **Gemini 网页版** | 啃含图大 PDF、生成无文字封面 | 内置浏览器登录 + `orca upload` 传文件 | `gemini_web_guard` 限流：每日 ≤ 4 次、间隔 ≥ 120 秒，遇验证锁死当天 |

## 2. 核心链路拆解

![Orca 任务三路分流与码道回退示意图](../../assets/06_AI工程与工具链/01_orca_quota_routing_arch.png)

### 2.1 弃用桌面窗口，把码道 CLI 包成 MCP 工具

我最初装的是桌面版 `CodeArts.exe`，但靠脚本点窗口又慢又容易丢焦点。换成同账号官方命令行 `codearts`（v26.12.5）后，配好 `CODEARTS_CLI_AK` 和 `CODEARTS_CLI_SK` 环境变量，就能在后台安静跑 `codearts run`。

接着用纯标准库写好 `server.py`，通过 `orca bot tools add` 挂给资料整理机器人，暴露 `codearts_list_models`、`codearts_run`、`codearts_stats`、`codearts_reset_state`、`quota_router_status` 和 `gemini_web_guard`。

实测拉出的 9 个模型按倍率挑着用最划算：`glm-5.3-flash`（0.08x）洗网页与排版，`deepseek-v4.1-flash-1017`（0.12x）提日志，`glm-5.3`（0.79x）比对文件差异，`kimi-k3.1-pro`（1.63x）啃长手册。这 9 个模型全是纯文本（`image: false`），不能读图，因此画图和视觉质检一律留在 Antigravity 里做。

### 2.2 免费积分烧光了，怎么不断活？

这里有个省心的巧处：码道只是挂在机器人身上的工具，没换掉机器人本体。`server.py` 用 `runtime_state.json` 记当天状态，输出命中 `积分不足`、`quota`、`credit` 或 `429` 就写下当日熔断标记（次日 00:00 清零，早上领新积分可调 `codearts_reset_state` 解锁）。

熔断后再调 `codearts_run`，脚本不再启子进程，直接返回 `AUTO_FAILOVER_TRIGGERED` 回退指令，并故意设 `isError: false`。说白了，就是别让上层 Agent 以为工具报错而停工，让它直接切回自带的 Antigravity 把活干完，再配合 `quota_router_status` 查余量调度。

### 2.3 网页版低频借用与防封约束

实测旧版开源 `gemini` CLI 登个人号已下线并迁往 Antigravity；而 `gemini.google.com` 与桌面端共用 Pro 池，逆向抓 Cookie 刷接口极易封号，直接排除。

稳妥做法是在 Orca 内置浏览器手动登录一次并固定干净节点，只用 `orca upload` 低频传含图大 PDF 或生无文字封面，并用 `gemini_web_guard` 卡死频率硬限制：每日 ≤ 4 次、间隔 ≥ 120 秒、单标签零并发，遇人机验证（CAPTCHA）或风控提示立刻锁死当天配额。

团队协作再加两道约束：同账号机器人一律串行错峰派单，降低并发风控风险；码道粗稿必过 `方案架构师` 严审，抓幻觉、AI 套话和逻辑跳步，返工最多 1 次，不达标即由主力旗舰接管。

### 2.4 底部状态栏：不切网页也能看实时余额

跑顺后还剩个小别扭：码道 CLI 没法查余量（精确数字只在网页端「套餐与用量」页），网页版 Gemini 也不公布剩余百分比。我在 E 盘基于 Orca `trusted-worker` 写了 `local.quota-monitor`（v0.2.0），删掉占地方的侧边栏 `panels`，只留底部 `statusBarItems` 与 `quota.refresh`。窗口底下常驻 `码道: 9099.32分 | 网页Gemini: 0/4`，悬停可看当日即将到期积分（如 `99.32`）与冷却倒计时。

![Orca 底部额度状态栏插件数据流](../../assets/06_AI工程与工具链/02_quota_statusbar_dataflow.png)

后台 Node 进程每 60 秒读一次 `runtime_state.json`；若内置浏览器开着码道「套餐与用量」页，就调 `orca eval` 读 `document.body.innerText` 同步余额（点击带 30 秒防抖刷新），每天 08:50 领积分任务跑完也会写回 `codearts_credit_remaining`。

## 3. 关键代码与实测输出

桥接脚本最核心的一步，是绕过 `cmd.exe` 直调 `codearts.exe`，并在退出码之外用关键词兜底判错：

```python
proc = subprocess.run(
    cmd, cwd=workdir, env=env,
    capture_output=True, text=True, encoding="utf-8", errors="replace",
    timeout=timeout,
    shell=False,  # 绕过 cmd.exe，防止多行中文 prompt 被引号截断
)
stdout_clean = strip_ansi(proc.stdout)
stderr_clean = strip_ansi(proc.stderr)
combined = f"{stdout_clean}\n{stderr_clean}"
quota_hit = is_quota_exhausted_text(combined)
has_runtime_error = (  # 返回码为 0 时仍按关键词兜底判错
    proc.returncode != 0
    or quota_hit
    or "Error:" in stderr_clean
    or "认证失败" in combined
    or "访问异常" in stdout_clean
)
```

调用 `gemini_web_guard(action="status")` 的实测返回：

```text
{"allowed_now": true, "today_count": 0, "daily_limit": 4,
 "seconds_since_last": null, "min_interval_sec": 120,
 "risk_locked": false, "risk_reason": ""}
```

## 4. 实操踩到的 6 个真坑

1. **调 `codearts.cmd` 吞换行还搞挂 MCP**：`shell=True` 调 `.cmd` 会被 `cmd.exe` 引号截断多行中文，退出时 `cls`/`chcp` 还污染 stdout；改用 `shell=False` 直调 `codearts.exe`、补齐目录变量并正则剥离 ANSI 后解决。
2. **`setx` 粘贴带回车导致鉴权失败**：`codearts models` 正常，跑 `codearts run` 报 `Error: Header 'Authorization' has invalid value`；因粘贴末尾回车把 `"你的AccessKeyId"` 存进了环境变量，改用面板或 `Read-Host` 写入并加 `isascii()` 校验即可。
3. **`codearts.exe` 报错时退出码竟仍为 `0`**：部分认证或排队失败时 `returncode` 还是 `0`，光看退出码会误判成功；改成同时扫描 stdout/stderr 中的 `Error:`、`认证失败`、`积分不足`、`429`。
4. **`orca bot set` 跨引擎改模型当场罢工**：把 Codex 机器人硬改成 `gemini-4-neon` 时命令不拦截，唤醒直接报无效模型；跨引擎只能新建对应引擎机器人替换。
5. **`codearts run -f` 把提示词当文件名吞掉**：`-f` 后缺 `--` 会让 CLI 把提示词当路径报 `File not found`，且超时超 180 秒会被 MCP 硬杀；补上 `--` 并将默认超时压到 110 秒后跑通。
6. **插件调 `orca` 误拉起桌面主程序**：Node 进程在 `E:\Orca` 下调 `execFile('orca', ...)` 报 `Cannot find module 'E:\Orca\account'`，因命中了同目录 Electron 主程序 `Orca.exe`；显式指向 `ORCA_CLI_COMMAND` 或 `E:\Orca\resources\bin\orca.exe`，并用 `orca eval` 读已开页文本即可。

## 5. 一句话复盘

把闲置额度用起来不必魔改底层，靠薄薄一层本地 MCP 脚本和状态栏把分工边界、熔断回退、频率上限钉进代码，脏活有人分担、主力额度省着用，多机器人协作才跑得稳。

---

> **参考与来源**：依据当日记录 [2026-12-20_orca_quota_integration.md](../../inbox/2026-12-20_orca_quota_integration.md) 与本地 `codearts-mcp`、`local.quota-monitor` 实测整理；借鉴 [style_guide.md](../../references/style_guide.md) 中小林coding、零壹技术栈的“前置对照表 + 单向链路图”及宋宝华、掘金实战文的排障叙事。
