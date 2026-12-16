import asyncio
import os
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def probe(name):
    async with (
        asyncio.timeout(30),
        stdio_client(
            StdioServerParameters(
                command=str(Path.home() / ".local/bin/ucm-native"),
                args=[name],
                env={
                    k: v
                    for k, v in os.environ.items()
                    if k in ("XDG_RUNTIME_DIR", "DBUS_SESSION_BUS_ADDRESS")
                },
            ),
            errlog=open(os.devnull, "w"),
        ) as streams,
        ClientSession(*streams) as s,
    ):
        await s.initialize()
        tools = (await s.list_tools()).tools
        print(name, len(tools), ",".join(t.name for t in tools)[:1700], flush=True)


async def main():
    for n in sys.argv[1:]:
        try:
            await probe(n)
        except Exception as e:
            print(n, "ERROR", type(e).__name__)


asyncio.run(main())
