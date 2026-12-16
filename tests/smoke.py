import asyncio
import json
import sys
import zipfile
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[1]


async def main():
    async with (
        stdio_client(
            StdioServerParameters(
                command=str(
                    Path(sys.argv[1]).absolute()
                    if len(sys.argv) > 1
                    else ROOT / "launch"
                )
            )
        ) as streams,
        ClientSession(*streams) as s,
    ):
        await s.initialize()
        assert {t.name for t in (await s.list_tools()).tools} == {"search", "execute"}

        async def call(code="", name="execute", fail=False, **opts):
            result = await s.call_tool(name, {"code": code, **opts})
            txt = result.content[0].text
            print(name, txt[:210], flush=True)
            assert bool(result.isError) == fail, txt[:1000]
            return txt

        names = json.loads(await call(name="search"))
        assert "paper.get_search_cache_status" in names and "fetch.fetch_text" in names, names
        assert {
            "bps.list_domains",
            "zotero.zotero_get_recent",
            "perplexity.perplexity_search",
        } <= set(names)
        assert not {
            "zotero.zotero_delete_item",
            "zotero.zotero_update_item",
            "bps.cache_clear",
        } & set(names)
        assert json.loads(await call("return tools.length", name="search")) == len(
            names
        )
        assert json.loads(await call("const x:number=21; return x*2")) == 42
        py = {"runtime": "python"}
        assert await call("print(sum(data))", prepare="return [20,22]", **py) == "42"
        assert (
            await call(
                "x=42; print((await tools['paper.get_search_cache_status']())['content'][0]['type'])",
                persist=True,
                **py,
            )
            == "text"
        )
        assert await call("print(x)", persist=True, **py) == "42"
        assert await call("print('x' in globals())", **py) == "False"
        assert (
            await call("print('x' in globals())", reset=True, persist=True, **py)
            == "False"
        )
        await call("print('abcdef')", max_length=3, fail=True, **py)
        await call(
            "await tools['save_artifact'](name='../a.txt',content='YQ==')",
            artifacts=True,
            fail=True,
            **py,
        )
        await call(
            "await tools['save_artifact'](name='a.txt',content='YQ==')", fail=True, **py
        )
        await call("await tools['bad.tool']()", fail=True, **py)
        await call("while True: pass", timeout=2, persist=True, fail=True, **py)
        assert await call("print(6*7)", **py) == "42"
        await call("while(true){}", timeout=2, fail=True)
        assert json.loads(await call("return 42")) == 42
        assert (
            await call(
                "import sklearn, statsmodels.api, seaborn, sympy, bs4, lxml, numpy, PIL; print(42)",
                **py,
            )
            == "42"
        )
        if "--export" in sys.argv:
            txt = await call(
                (ROOT / "examples/academic.py").read_text(), artifacts=True, **py
            )
            files = [Path(f) for f in json.loads(txt.splitlines()[-1])["artifacts"]]
            assert len(files) == 5
            for f in files:
                assert f.stat().st_size > 512
                if f.suffix in (".xlsx", ".docx", ".pptx"):
                    with zipfile.ZipFile(f) as z:
                        assert z.testzip() is None
                elif f.suffix == ".png":
                    assert f.read_bytes().startswith(b"\x89PNG")
                else:
                    assert f.read_bytes().startswith(b"%PDF")
            print(files[0].parent)


asyncio.run(main())
