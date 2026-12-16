#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
bin="$HOME/.local/bin"
skill="$HOME/.agents/skills/code-mode"
for name in cmcp-hybrid cmcp-call; do
    cp -Pp "$name" "$bin/.$name.$$"
    mv -Tf "$bin/.$name.$$" "$bin/$name"
done
install -m 600 SKILL.md "$skill/SKILL.md"
install -m 600 openai.yaml "$skill/agents/openai.yaml"
