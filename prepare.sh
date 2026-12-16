#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
d="$HOME/.local/share/ucm"
mkdir -p "$d"
if [[ ! -x "$d/venv/bin/python" ]]; then uv venv --python 3.12 "$d/venv"; fi
uv pip sync --python "$d/venv/bin/python" host.lock
if [[ ! -d "$d/lite" ]]; then
  temp=$(mktemp -d "$d/build.XXXXXX")
  git clone -q https://github.com/redhat-et/codemode-lite.git "$temp/lite"
  git -C "$temp/lite" checkout -q --detach 9a559ba292495869162caa895f6aa3190c9e02be
  git -C "$temp/lite" apply "$PWD/podman.patch"
  mv "$temp/lite" "$d/lite"
  rmdir "$temp"
fi
[[ $(git -C "$d/lite" rev-parse HEAD) == 9a559ba292495869162caa895f6aa3190c9e02be ]]
git -C "$d/lite" apply --reverse --check "$PWD/podman.patch"
