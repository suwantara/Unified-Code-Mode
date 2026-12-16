import asyncio
import json
import sys
import tempfile
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[1]


async def main():
    with tempfile.TemporaryDirectory() as d:
        cfg = Path(d) / ".config/ucm/providers.json"
        cfg.parent.mkdir(parents=True)
        providers = ["tmustier", "mcg", "acoyfellow", "jx", "cloudflare"]
        settings = {
            p: {
                "enabled": True,
                "command": sys.executable,
                "args": [str(ROOT / "tests/mock.py")],
            }
            for p in providers
        }
        cfg.write_text(json.dumps(settings))
        cmd = StdioServerParameters(command=str(ROOT / "launch"), env={"HOME": d})
        (Path(d) / ".local/share").mkdir(parents=True)
        (Path(d) / ".local/share/ucm").symlink_to(Path.home() / ".local/share/ucm")
        async with stdio_client(cmd) as streams, ClientSession(*streams) as s:
            await s.initialize()
            for p in providers:
                r = await s.call_tool("search", {"provider": p})
                assert not r.isError, r
                result = await s.call_tool("execute", {"provider": p, "code": "test"})
                assert result.content[0].text == p + ":test", result
                print(p, "OK", flush=True)
            settings["mcg"]["field"] = "invalid"
            cfg.write_text(json.dumps(settings))
            assert (
                await s.call_tool("execute", {"provider": "mcg", "code": "test"})
            ).isError
            assert (
                await s.call_tool("execute", {"provider": "unknown", "code": "test"})
            ).isError


asyncio.run(main())
