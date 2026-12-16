"""Optional, explicitly configured MCP providers. No user-supplied commands or endpoints."""

import json
import os
from contextlib import AsyncExitStack
from pathlib import Path
from urllib.parse import urlsplit

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamablehttp_client

# Default contracts. Validate with tools/list rather than assuming a remote version.
PROFILES = {
    "tmustier": ("exec", "code"),
    "mcg": ("execute_script", "script"),
    "acoyfellow": ("execute", "code"),
    "jx": ("execute_code", "code"),
    "cloudflare": ("code", "code"),
}


def configured():
    path = Path.home() / ".config/ucm/providers.json"
    if not path.exists():
        return {}
    settings = json.loads(path.read_text())
    return {
        k: v for k, v in settings.items() if k in PROFILES and v.get("enabled") is True
    }


async def external(provider, code=None):
    cfg = configured().get(provider)
    if not cfg:
        raise ValueError("Provider not enabled. Use search(query='@providers').")
    tool, field = PROFILES[provider]
    tool = cfg.get("tool", tool)
    field = cfg.get("field", field)
    async with AsyncExitStack() as stack:
        if "url" in cfg:
            parsed = urlsplit(cfg["url"])
            if parsed.scheme != "https" and not (
                parsed.scheme == "http"
                and parsed.hostname in ("localhost", "127.0.0.1", "::1")
            ):
                raise ValueError("Use HTTPS or localhost")
            headers = {}
            if cfg.get("token_env"):
                headers["Authorization"] = "Bearer " + os.environ[cfg["token_env"]]
            streams = await stack.enter_async_context(
                streamablehttp_client(cfg["url"], headers=headers)
            )
        else:
            if not Path(cfg["command"]).is_absolute():
                raise ValueError("Absolute executable required")
            streams = await stack.enter_async_context(
                stdio_client(
                    StdioServerParameters(
                        command=cfg["command"], args=cfg.get("args", [])
                    )
                )
            )
        session = await stack.enter_async_context(ClientSession(*streams[:2]))
        await session.initialize()
        match = next(
            (t for t in (await session.list_tools()).tools if t.name == tool), None
        )
        if not match or field not in match.inputSchema.get("properties", {}):
            raise ValueError(
                f"Incompatible provider contract: {provider}/{tool}/{field}"
            )
        if code is None:
            return json.dumps(match.model_dump(exclude_none=True), ensure_ascii=False)
        result = await session.call_tool(tool, {**cfg.get("defaults", {}), field: code})
        if result.isError:
            raise ValueError(f"{provider} failed")
        return result.content
