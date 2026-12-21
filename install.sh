#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "$0")" && pwd)"

mkdir -p "$HOME/.gemini/config/rules" "$HOME/.gemini/config/plugins" "$HOME/.gemini/antigravity/bin"

cp "$REPO_DIR/rules/language-zh.md" "$HOME/.gemini/config/rules/language-zh.md"
for plugin in step-token-badge usage-monitor blender-mcp github-radar; do
  if [ -d "$REPO_DIR/plugins/$plugin" ]; then
    cp -R "$REPO_DIR/plugins/$plugin" "$HOME/.gemini/config/plugins/"
  fi
done
cp "$REPO_DIR/bin/antigravity-hans" "$HOME/.gemini/antigravity/bin/antigravity-hans"
chmod +x "$HOME/.gemini/antigravity/bin/antigravity-hans"

"$HOME/.gemini/antigravity/bin/antigravity-hans" --service install --app || true

echo "恢复完成！请完全退出并重开 Antigravity 以加载中文界面与全部插件。"
