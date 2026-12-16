"""Unified Code Mode. Only trusted configuration selects worker processes."""

import asyncio
import base64
import json
import os
import re
import signal
import sys
import tempfile
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from mcp.server.fastmcp import FastMCP
from mcp.types import ImageContent, TextContent

from research import Broker
from providers import PROFILES, configured, external

ROOT = Path(__file__).resolve().parent
HOME = Path.home()
sys.path.insert(0, str(HOME / ".local/share/ucm/lite"))
from codemode.backends.podman_backend import PodmanBackend
from codemode.engine import CodeMode

IMAGE = "localhost/ucm-academic:1"
LIMIT = 40000
lock = asyncio.Lock()
broker = Broker()


def dump(obj):
    return json.dumps(obj, ensure_ascii=True, allow_nan=False, separators=(",", ":"))


def block(text):
    return TextContent(type="text", text=text)


async def send(p, msg):
    p.stdin.write((dump(msg) + "\n").encode())
    await p.stdin.drain()


async def stop(p):
    if p and p.returncode is None:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        await asyncio.wait_for(p.wait(), 4)


class CMCP:
    p = None
    serial = 0
    catalog = None
    errf = None

    def err_tail(self):
        if not self.errf:
            return ""
        try:
            self.errf.seek(0)
            return self.errf.read(2000).decode(errors="replace").strip()
        except OSError:
            return ""

    async def rpc(self, method, params, notify=False):
        self.serial += 1
        msg = {"jsonrpc": "2.0", "method": method, "params": params}
        if not notify:
            msg["id"] = self.serial
        await send(self.p, msg)
        if notify:
            return
        while line := await self.p.stdout.readline():
            answer = json.loads(line)
            if answer.get("id") == self.serial:
                if "error" in answer:
                    raise ValueError(answer["error"].get("message", "RPC error"))
                return answer["result"]
        tail = self.err_tail()
        raise RuntimeError("cmcp worker disconnected" + (": " + tail if tail else ""))

    async def close(self):
        p, self.p = self.p, None
        self.catalog = None
        await stop(p)
        if self.errf:
            self.errf.close()
            self.errf = None

    async def call(self, name, code, limit=LIMIT):
        try:
            if not self.p or self.p.returncode is not None:
                self.catalog = None
                if self.errf:
                    self.errf.close()
                self.errf = tempfile.TemporaryFile()
                self.p = await asyncio.create_subprocess_exec(
                    str(ROOT / "cmcp-worker"),
                    await broker.start(),
                    cwd=ROOT,
                    stdin=-1,
                    stdout=-1,
                    stderr=self.errf.fileno(),
                    limit=8 * 1024**2,
                    start_new_session=True,
                )
                await self.rpc(
                    "initialize",
                    {
                        "protocolVersion": "2025-06-18",
                        "capabilities": {},
                        "clientInfo": {"name": "ucm", "version": "1"},
                    },
                )
                await self.rpc("notifications/initialized", {}, True)
            r = await self.rpc(
                "tools/call",
                {"name": name, "arguments": {"code": code, "max_length": limit}},
            )
        except BaseException:
            await self.close()
            raise
        if r.get("isError"):
            raise ValueError(r["content"][0]["text"][:2000])
        return r["content"]

    async def value(self, name, code):
        parts = await self.call(name, code, 1_000_000)
        if len(parts) != 1 or parts[0]["type"] != "text":
            raise ValueError("Python bridge requires JSON data")
        return json.loads(parts[0]["text"])

    async def names(self):
        if self.catalog is None:
            entries = await self.value(
                "search", "return tools.map(t=>t.server+'.'+t.name)"
            )
            self.catalog = {
                n
                for n in entries
                if re.fullmatch(r"(paper|fetch|zotero|bps|perplexity)\.[\w-]+", n)
            }
        return self.catalog


cmcp = CMCP()


class Python:
    def __init__(self):
        self.p = self.name = self.tmp = None

    async def start(self):
        if self.p and self.p.returncode is None:
            return
        await self.close()
        self.tmp = tempfile.TemporaryDirectory(prefix="ucm-")
        script = Path(self.tmp.name) / "entrypoint.py"
        script.write_text(PodmanBackend._render_entrypoint([]))
        script.chmod(0o644)
        self.name = "ucm-" + uuid.uuid4().hex
        cmd = PodmanBackend(
            image=IMAGE, memory="2g", cpus="2", runtime="/usr/bin/podman"
        )._build_cmd(self.tmp.name)
        cmd[2:2] = [
            "--name",
            self.name,
            "--pull=never",
            "--timeout=1800",
            "--label=app=ucm-academic",
        ]
        self.p = await asyncio.create_subprocess_exec(
            *cmd,
            stdin=-1,
            stdout=-1,
            stderr=-1,
            limit=12 * 1024**2,
            start_new_session=True,
        )

    async def close(self):
        p, self.p = self.p, None
        if p and p.returncode is None:
            p.stdin.close()
            try:
                await asyncio.wait_for(p.wait(), 1)
            except TimeoutError:
                await stop(p)
        if self.name:
            proc = await asyncio.create_subprocess_exec(
                "/usr/bin/podman",
                "rm",
                "--force",
                "--ignore",
                "--time=0",
                self.name,
                stdout=-3,
                stderr=-3,
            )
            await asyncio.wait_for(proc.wait(), 6)
            self.name = None
        if self.tmp:
            self.tmp.cleanup()
            self.tmp = None

    async def proxy(self, payload, exports):
        kind = payload["type"]
        tool = payload.get("tool", "")
        if kind == "discover":
            return sorted(await cmcp.names())
        if kind == "schema" and tool in await cmcp.names():
            return await cmcp.value(
                "search",
                "return tools.find(t=>t.server+'.'+t.name===" + dump(tool) + ")",
            )
        if kind == "search":
            return sorted(
                n for n in await cmcp.names() if payload["query"].lower() in n.lower()
            )
        if kind != "call_tool":
            raise ValueError("Unsupported RPC")
        args = payload["arguments"]
        if not isinstance(args, dict):
            raise TypeError("Object parameters required")
        if tool == "save_artifact":
            if exports is None:
                raise ValueError("Set artifacts=true to enable export")
            name = args["name"]
            if not re.fullmatch(
                r"[a-zA-Z0-9_-]{1,80}\.(pdf|png|xlsx|csv|docx|pptx|json|txt)", name
            ):
                raise ValueError("Unsupported filename")
            raw = base64.b64decode(args["content"], validate=True)
            if (
                len(exports) >= 5
                or sum(map(len, exports.values())) + len(raw) > 8_000_000
            ):
                raise ValueError("Export limit exceeded")
            exports[name] = raw
            return name
        if tool not in await cmcp.names():
            raise ValueError("Use a registered fetch.* or paper.* tool")
        server, method = tool.split(".", 1)
        result = await cmcp.value(
            "execute", f"return await {server}[{dump(method)}]({dump(args)})"
        )
        if result.get("isError") or result.get("error"):
            raise ValueError("Upstream request failed")
        return result

    async def run(self, code, limit, artifacts):
        valid, msg = CodeMode.validate_code(code, require_main=False)
        if not valid:
            raise ValueError(msg)
        await self.start()
        await send(self.p, {"type": "execute", "code": code})
        out = []
        errors = []
        size = calls = 0
        exports = {} if artifacts else None
        while line := await self.p.stdout.readline():
            m = json.loads(line)
            kind = m["type"]
            if kind in ("stdout", "stderr"):
                size += len(m["data"])
                if size > limit:
                    raise ValueError("Output limit exceeded. Summarize the data.")
                (out if kind == "stdout" else errors).append(m["data"])
            elif kind == "rpc_request":
                calls += 1
                if calls > 32:
                    raise ValueError("Max 32 bridge requests per execution")
                payload = m["payload"]
                result = await self.proxy(payload, exports)
                if payload["type"] == "call_tool":
                    result = {"success": True, "result": result}
                await send(
                    self.p, {"type": "rpc_response", "id": m["id"], "payload": result}
                )
            elif kind == "execution_done":
                if not m.get("success"):
                    raise ValueError(
                        "".join(errors)[-2000:] or "Python execution failed"
                    )
                text = "".join(out).rstrip()
                if errors:
                    text += "\n" + "".join(errors)[-1200:]
                if exports:
                    dest = HOME / "Documents/Code-Mode-Exports" / uuid.uuid4().hex
                    dest.mkdir(mode=0o700, parents=True)
                    for name, raw in exports.items():
                        (dest / name).write_bytes(raw)
                    text += "\n" + dump({"artifacts": [str(dest / n) for n in exports]})
                return text or "OK (use print for output)"
            else:
                raise ValueError("Invalid worker message")
        reason = (await self.p.stderr.read(1500)).decode(errors="replace")
        raise RuntimeError("Python worker exited without completion: " + reason)


persistent = Python()


@asynccontextmanager
async def lifespan(app):
    try:
        yield {}
    finally:
        await asyncio.gather(persistent.close(), cmcp.close())
        await broker.close()


app = FastMCP("Unified Code Mode", lifespan=lifespan, log_level="WARNING")


def bounded(parts, limit):
    if isinstance(parts, str):
        parts = [block(parts)]
    parts = [
        (ImageContent if p["type"] == "image" else TextContent)(**p)
        if isinstance(p, dict)
        else p
        for p in parts
    ]
    if (
        sum(len(getattr(p, "text", "")) for p in parts) > limit
        or sum(len(getattr(p, "data", "")) for p in parts) > 6_000_000
    ):
        raise ValueError("Output too large. Filter the result.")
    return parts


@app.tool(structured_output=False)
async def search(
    code: str = "", query: str = "", max_length: int = LIMIT, provider: str = "local"
):
    """Filter the shared catalog. Use query for keywords, @providers for adapters, or a TypeScript body returning a subset of tools. For an enabled external provider return its execution schema."""
    if not 1 <= max_length <= LIMIT:
        raise ValueError("max_length must be 1..40000")
    async with lock, asyncio.timeout(40):
        if provider != "local":
            return bounded(await external(provider), max_length)
        if query == "@providers":
            enabled = configured()
            return bounded(
                dump(
                    {
                        "local": ["typescript", "python"],
                        "optional": {k: k in enabled for k in PROFILES},
                    }
                ),
                max_length,
            )
        if code and query:
            raise ValueError("Choose code or query")
        if not code:
            code = (
                "const q="
                + dump(query.lower())
                + ";return tools.filter(t=>(t.server+'.'+t.name+' '+t.description).toLowerCase().includes(q)).map(t=>t.server+'.'+t.name)"
            )
        if len(code) > 32000:
            raise ValueError("Search code too long")
        return bounded(await cmcp.call("search", code, max_length), max_length)


@app.tool(structured_output=False)
async def execute(
    code: str,
    runtime: Literal["typescript", "python"] = "typescript",
    max_length: int = LIMIT,
    timeout: int = 45,
    prepare: str = "",
    persist: bool = False,
    reset: bool = False,
    artifacts: bool = False,
    provider: str = "local",
):
    """Run TypeScript (default; return a value) or Python (print results) with shared fetch, paper, bps, zotero and perplexity (key required) tools. Python: await tools['paper.get_search_cache_status'](). Optional prepare is a TS body whose JSON result becomes Python variable data. Fresh Podman per call unless persist=true. reset clears session. artifacts enables save_artifact(name,content=base64) via tools. External providers require explicit configuration and selection."""
    if (
        len(prepare) > 32000
        or not 1 <= max_length <= LIMIT
        or not 1 <= timeout <= 75
        or len(code) > 256000
    ):
        raise ValueError("Limits: 40000 output chars, 75 seconds, 256000 code chars")
    async with lock:
        if runtime == "typescript":
            if persist or reset or artifacts or prepare:
                raise ValueError("Session and export flags require runtime=python")
            try:
                async with asyncio.timeout(timeout):
                    if provider != "local":
                        return bounded(await external(provider, code), max_length)
                    return bounded(
                        await cmcp.call("execute", code, max_length), max_length
                    )
            except TimeoutError:
                raise ValueError("Execution timed out")
        if provider != "local":
            raise ValueError("Python uses the local Podman runtime")
        if reset:
            await persistent.close()
        worker = persistent if persist else Python()
        keep = False
        try:
            async with asyncio.timeout(timeout):
                if prepare:
                    ok, reason = CodeMode.validate_code(code, require_main=False)
                    if not ok:
                        raise ValueError(reason)
                    payload = await cmcp.value("execute", prepare)
                    code = "data=json.loads(" + repr(dump(payload)) + ")\n" + code
                result = bounded(
                    await worker.run(code, max_length, artifacts), max_length
                )
                keep = persist
                return result
        except TimeoutError:
            raise ValueError("Python execution timed out; worker reset")
        finally:
            if not keep:
                await worker.close()


if __name__ == "__main__":
    os.umask(0o077)
    app.run(transport="stdio")
