#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
d="$HOME/.local/share/ucm"
bin="$HOME/.local/bin"
skill="$HOME/.agents/skills/code-mode"
mkdir -p "$d/releases" "$d/backups"
[[ -x "$d/venv/bin/python" && -x "$HOME/.cargo/bin/cmcp" ]]
[[ -f "$HOME/.local/share/cmcp/hybrid/config.toml" ]]
podman image exists localhost/ucm-academic:1
release=$(mktemp -d "$d/releases/v1.XXXXXX")
install -m 700 launch cmcp-worker ucm-call "$release"
install -m 600 gateway.py providers.py research.py research_worker.py research.json research.toml "$release"
"$release/ucm-call" search --query get_search_cache_status | grep -q paper.get_search_cache_status
echo 'print(6*7)' | "$release/ucm-call" execute --runtime python | grep -qx 42
backup="$d/backups/$(basename "$release")"
mkdir "$backup"
cp -Pp "$bin/cmcp-hybrid" "$bin/cmcp-call" "$skill/SKILL.md" "$skill/agents/openai.yaml" "$backup/"
install -m 700 rollback.sh "$backup/rollback.sh"
trap '"$backup/rollback.sh"' ERR
install -m 600 skill/SKILL.md "$skill/SKILL.md"
install -m 600 skill/agents/openai.yaml "$skill/agents/openai.yaml"
for pair in cmcp-hybrid:launch cmcp-call:ucm-call; do
  name=${pair%:*}
  ln -s "$release/${pair#*:}" "$bin/.$name.$$"
  mv -Tf "$bin/.$name.$$" "$bin/$name"
done
echo "Active: $release"
echo "Rollback: $backup/rollback.sh"
