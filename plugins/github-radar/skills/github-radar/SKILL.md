---
name: github-radar
description: 实时采集 GitHub 热门与有趣项目排行（GitHub Trending 仓库榜、Trending 开发者榜、HelloGitHub 中文有趣精选榜、近 N 天新锐黑马榜），自动适配 macOS 系统代理并输出结构化 JSON 或 Markdown 日报。当用户要求采集/抓取/查看 GitHub 排行、热门项目、有趣开源项目、热门开发者、黑马项目、HelloGitHub 或生成 GitHub 每日/每周中文榜单简报时使用。
---

# GitHub Radar（GitHub 有趣榜单采集技能）

使用内置的零依赖 Python 采集脚本，一次性拉取 GitHub 四类高质量榜单，并用自然简练的中文为用户筛选、翻译、点评每个项目的亮点与玩法。

## 采集脚本位置

`~/.gemini/config/plugins/github-radar/skills/github-radar/scripts/collect_github_ranks.py`

脚本使用系统 `/usr/bin/python3` 运行，零第三方依赖，自动读取环境变量或 macOS `scutil --proxy` 代理配置。

## 支持的模式与参数

```bash
# 1. 一键采集四榜合集（默认各取前 10，输出 JSON 便于整理中文点评）
/usr/bin/python3 ~/.gemini/config/plugins/github-radar/skills/github-radar/scripts/collect_github_ranks.py \
  --source all --since daily --limit 10 --format json

# 2. 仅采集 GitHub Trending 仓库榜（支持 daily / weekly / monthly 与 --lang）
/usr/bin/python3 ~/.gemini/config/plugins/github-radar/skills/github-radar/scripts/collect_github_ranks.py \
  --source trending --since weekly --lang python --limit 15 --format json

# 3. 仅采集 GitHub Trending 开发者榜
/usr/bin/python3 ~/.gemini/config/plugins/github-radar/skills/github-radar/scripts/collect_github_ranks.py \
  --source developers --since daily --limit 15 --format json

# 4. 仅采集 HelloGitHub 有趣开源项目中文精选榜（featured / hot / last）
/usr/bin/python3 ~/.gemini/config/plugins/github-radar/skills/github-radar/scripts/collect_github_ranks.py \
  --source hellogithub --hg-sort featured --limit 15 --format json

# 5. 挖掘近 N 天刚爆火的新锐黑马榜（可按 --topic 或 --lang 过滤）
/usr/bin/python3 ~/.gemini/config/plugins/github-radar/skills/github-radar/scripts/collect_github_ranks.py \
  --source rising --days 7 --topic ai --min-stars 100 --limit 15 --format json

# 6. 直接导出 Markdown 榜单日报文件
/usr/bin/python3 ~/.gemini/config/plugins/github-radar/skills/github-radar/scripts/collect_github_ranks.py \
  --source all --since daily --limit 10 --format markdown --save ~/Desktop/github-radar-daily.md
```

## 工作流程

1. **按用户意图选榜单**：
   - 用户泛问“有趣排行 / 热门榜单 / 今天的开源好项目”：优先跑 `--source all --limit 8`（同时覆盖 Trending 趋势、HelloGitHub 趣味精选与近 7 天新锐黑马），或重点突出 `hellogithub` + `trending` + `rising`。
   - 用户问特定方向（如 AI、游戏、3D/Blender、Rust、Python）：加上 `--lang` 和/或 `--topic`，并用 `rising` 挖黑马。
   - 用户在看开发者榜或询问牛人/作者：跑 `--source developers`。
2. **中文化高质量呈现**：
   - 不要只粘贴原始英文 description；将每个项目的核心价值翻译/提炼成**一句话中文亮点**（它解决什么痛点、为什么好玩/值得 Star）。
   - 附上可点击的 GitHub 仓库链接、编程语言、总 Star 数与当日/周期增量。
   - 当用户需要留存或定时推送时，使用 `--format markdown --save <path>` 保存本地文件，并可提示用户用 `/schedule` 设置每日定时播报。
