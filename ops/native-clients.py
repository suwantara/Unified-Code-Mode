"""Add missing native servers only, preserving all previous client settings."""

import json
import os
import shutil
import tempfile
import tomllib
from pathlib import Path

h = Path.home()
cmd = str(h / ".local/bin/ucm-native")
backup = h / ".local/state/ucm-audit/initial"
backup.mkdir(exist_ok=True, parents=True)
files = {
    "codex": h / ".codex/config.toml",
    "claude": h / ".claude.json",
    "agy": h / ".gemini/config/mcp_config.json",
    "copilot": h / ".copilot/mcp-config.json",
    "vscode": h / ".config/Code/User/mcp.json",
}
if os.getenv("CODEX_HOME"):
    files["orca"] = Path(os.environ["CODEX_HOME"]) / "config.toml"
for client, path in files.items():
    original = path.read_text()
    changed = []
    is_toml = client in ("codex", "orca")
    convert = tomllib.loads if is_toml else json.loads
    data = convert(original)
    servers = data.setdefault(
        "mcp_servers" if is_toml else "servers" if client == "vscode" else "mcpServers",
        {},
    )
    assert "cmcp" in servers
    out = original
    for name in ("github", "dokploy", *os.environ.get("UCM_EXTRA_CLIENTS", "").split()):
        if name in servers or (
            name == "github" and any("github" in key for key in servers)
        ):
            continue
        if is_toml:
            out += f'\n[mcp_servers.{name}]\ncommand = "{cmd}"\nargs = ["{name}"]\nstartup_timeout_sec = 30\n'
        else:
            servers[name] = dict(command=cmd, args=[name])
            if client == "copilot":
                servers[name].update(type="local", tools=["*"])
            elif client != "agy":
                servers[name]["type"] = "stdio"
        changed.append(name)
    if not is_toml:
        out = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    convert(out)
    if changed:
        dest = backup / (client + "-" + path.name)
        if not dest.exists():
            shutil.copy2(path, dest)
            dest.chmod(0o600)
        with tempfile.NamedTemporaryFile(
            mode="w", dir=path.parent, delete=False
        ) as tmp:
            tmp.write(out)
        assert path.read_text() == original
        os.replace(tmp.name, path)
    print(client, changed)
