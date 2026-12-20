# Step Token Badge

在每次 Agent 执行步骤完成时，直接在对话流中以行内摘要的方式显示本步消耗的 Token（不弹出通知、不额外消耗模型上下文 Token）。

## 显示内容

- **本步消耗**：总 Token（新输入 / 缓存读取 / 输出）
- **本轮累计**：当前任务轮次多步执行时的累计 Token 与步数
- **会话累计**：当前对话累计总 Token

## 管理方式

在 Antigravity 左侧边栏 **Customizations** 中打开 **Step Token Badge** 即可随时开启、关闭或卸载。
