import asyncio
import os
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def run(name):
    cmd = StdioServerParameters(
        command=str(Path.home() / ".local/bin/ucm-native"), args=[name]
    )
    with open(os.devnull, "w") as null:
        async with (
            asyncio.timeout(30),
            stdio_client(cmd, errlog=null) as streams,
            ClientSession(*streams) as s,
        ):
            await s.initialize()
            tools = (await s.list_tools()).tools
            methods = [t.name for t in tools]
            action = "project-all" if name != "github" else "get_file_contents"
            args = (
                {}
                if name != "github"
                else {"owner": "assimelha", "repo": "cmcp", "path": "README.md"}
            )
            if action not in methods:
                print(
                    name,
                    len(methods),
                    [n for n in methods if n.startswith("project-")][:15],
                )
                return
            res = await s.call_tool(action, args)
            print(
                name,
                len(methods),
                action,
                "OK"
                if not res.isError
                and res.content
                and not any(
                    "unauthorized" in getattr(t, "text", "").lower()[:140]
                    for t in res.content
                )
                else "CHECK",
            )


async def main():
    for n in ["github", "dokploy", *os.environ.get("UCM_EXTRA_CLIENTS", "").split()]:
        try:
            await run(n)
        except Exception as e:
            print(n, type(e).__name__)


asyncio.run(main())
