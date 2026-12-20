# Ai插件（Antigravity 中文补丁与 Token 监控合集）

本仓库备份了 Antigravity 的中文界面/对话规则与 Token 消耗监控插件，方便在新设备上一键恢复。

## 包含内容

1. **`rules/language-zh.md`**：全局中文回复规则（始终使用简体中文对话，并在说明界面操作时保留英文原名）。
2. **`bin/antigravity-hans`**：`Antigravity-Hans` v0.5.8（macOS arm64），无损动态汉化 Antigravity 桌面端界面，不修改 `app.asar`。
3. **`plugins/step-token-badge`**：每步完成后直接在对话流中行内显示本步、本轮及会话累计 Token 消耗（不弹窗、不额外消耗模型 Token）。
4. **`plugins/usage-monitor`**：`Usage & Speed Monitor` v1.6.4，实时监控生成速度（tok/s）、TTFT、上下文窗口、配额池与历史消耗。
5. **`plugins/blender-mcp`**：Blender MCP 插件配置（连接本地 Blender 建模与渲染）。

## 一键恢复安装（macOS）

```bash
bash install.sh
```
