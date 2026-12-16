"""Read-only capability broker. Credentials stay in dedicated host subprocesses."""

import asyncio
import json
import os
import tempfile
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parent
ALLOWED = {
    "zotero": set(
        "zotero_search_items zotero_search_by_citation_key zotero_get_item_metadata zotero_get_collections zotero_get_collection_items zotero_get_item_children zotero_get_tags zotero_get_recent zotero_search_collections zotero_get_item_fulltext zotero_get_annotations zotero_get_notes zotero_read_pdf_pages zotero_get_pdf_outline".split()
    ),
    "bps": set(
        "list_domains resolve_domain list_subjects list_subject_categories list_variables list_vertical_variables list_derived_variables list_periods list_derived_periods list_units get_dynamic_data list_static_tables get_static_table list_press_releases get_press_release list_publications get_publication list_strategic_indicators get_trade_data list_infographics get_infographic list_census_events list_census_topics list_csa_categories list_csa_subjects list_csa_tables get_csa_table list_news get_news list_glossary search find_variable find_data compare_data get_trend get_ranking".split()
    ),
    "perplexity": {"perplexity_search"},
}


async def upstream(server, name=None, args=None):
    if server not in ALLOWED or (name and name not in ALLOWED[server]):
        raise ValueError("Tool outside read-only allowlist")
    env = {
        k: v
        for k, v in os.environ.items()
        if k in ("DBUS_SESSION_BUS_ADDRESS", "XDG_RUNTIME_DIR")
    }
    if server == "perplexity" and name and os.getenv("PERPLEXITY_API_KEY"):
        env["PERPLEXITY_API_KEY"] = os.environ["PERPLEXITY_API_KEY"]
    if server == "perplexity" and not name:
        env["PERPLEXITY_API_KEY"] = "schema-only-no-network"
    params = StdioServerParameters(
        command=str(Path.home() / ".local/bin/ucm-native"), args=[server], env=env
    )
    with open(os.devnull, "w") as null:
        async with (
            asyncio.timeout(35),
            stdio_client(params, errlog=null) as pair,
            ClientSession(*pair) as session,
        ):
            await session.initialize()
            if not name:
                return [
                    t.model_dump(exclude_none=True)
                    for t in (await session.list_tools()).tools
                    if t.name in ALLOWED[server]
                ]
            result = await session.call_tool(name, args)
            if result.isError:
                raise RuntimeError("Upstream error")
            return {
                "content": [
                    {"type": "text", "text": t.text}
                    for t in result.content
                    if t.type == "text"
                ]
            }


class Broker:
    def __init__(self):
        self.tmp = None
        self.tasks = set()
        self.slots = asyncio.Semaphore(3)

    async def start(self):
        if self.tmp:
            return self.tmp.name
        self.tmp = tempfile.TemporaryDirectory(prefix="ucm-bridge-")
        self.listener = await asyncio.start_unix_server(
            self.serve, path=self.tmp.name + "/rpc", limit=65536
        )
        return self.tmp.name

    async def serve(self, reader, writer):
        task = asyncio.current_task()
        self.tasks.add(task)
        source = ""
        try:
            async with asyncio.timeout(42), self.slots:
                source, tool, params = json.loads(await reader.readline())
                if (
                    source not in ALLOWED
                    or tool not in ALLOWED[source]
                    or not isinstance(params, dict)
                ):
                    raise ValueError()
                reply = json.dumps(await upstream(source, tool, params))
                if len(reply) > 1_000_000:
                    raise ValueError()
        except Exception:
            msg = {
                "perplexity": "Perplexity unavailable. Check API key and quota.",
                "zotero": "Zotero unavailable or request rejected. Check local API and query.",
                "bps": "BPS unavailable or request rejected. Check keyring and query.",
            }.get(source if isinstance(source, str) else "", "Access denied")
            reply = json.dumps(
                dict(isError=True, content=[dict(type="text", text=msg)])
            )
        finally:
            self.tasks.discard(task)
            if "reply" in locals():
                writer.write(reply.encode() + b"\n")
            writer.close()

    async def close(self):
        if self.tmp:
            self.listener.close()
            await self.listener.wait_closed()
            for task in list(self.tasks):
                task.cancel()
            await asyncio.gather(*self.tasks, return_exceptions=True)
            self.tmp.cleanup()
            self.tmp = None


if __name__ == "__main__":

    async def build():
        catalog = {}
        for server in ALLOWED:
            catalog[server] = await upstream(server)
            assert {t["name"] for t in catalog[server]} == ALLOWED[server], server
            print(server, len(catalog[server]))
        (ROOT / "research.json").write_text(
            json.dumps(catalog, indent=2, ensure_ascii=False) + "\n"
        )

    asyncio.run(build())
