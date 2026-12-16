#!/usr/bin/env bash
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
echo "Workspace: $work"
cd "$work"
git clone -q https://github.com/redhat-et/codemode-lite.git lite
git -C lite checkout -q --detach 9a559ba292495869162caa895f6aa3190c9e02be
git -C lite apply "$src/podman.patch"
uv venv --python 3.12 lite/.venv
export LITE="$work/lite" PYTHONDONTWRITEBYTECODE=1
py="$LITE/.venv/bin/python"
uv pip sync --python "$py" "$src/requirements.lock" > install.log 2>&1
npm ci --prefix lite --ignore-scripts --no-audit --no-fund
npm install --prefix fs --ignore-scripts --no-audit --no-fund @modelcontextprotocol/server-filesystem@2.4.3
export FS_BIN="$work/fs/node_modules/.bin/mcp-server-filesystem"
podman image exists docker.io/library/python:3.14-slim || podman pull docker.io/library/python:3.14-slim
podman image inspect docker.io/library/python:3.14-slim --format '{{.Digest}}'
cmcp --version
mkdir pair wasm
"$py" "$src/probe.py" | tee probe.txt
(cd wasm && "$py" "$src/bench.py" "${1:-30}" pyodide-wasm)
(cd pair && "$py" "$src/bench.py" "${1:-30}" cmcp podman)
echo "Results: $work/{pair,wasm}/samples.json"
