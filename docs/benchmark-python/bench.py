import contextlib
import json
import math
import os
import pathlib
import select
import shutil
import statistics
import subprocess as sp
import sys
import tempfile
import textwrap
import time

import tiktoken

P = pathlib.Path
lite = P(os.environ.get("LITE", "lite")).resolve()
node = shutil.which("node")
fs = os.environ.get("FS_BIN") or max(
    (P.home() / ".npm/_npx").glob("*/node_modules/.bin/mcp-server-filesystem"),
    key=lambda x: x.stat().st_mtime,
)
enc = tiktoken.get_encoding("o200k_base")


def tok(x):
    return len(enc.encode(json.dumps(x, separators=(",", ":"), ensure_ascii=False)))


def now():
    return time.perf_counter() * 1000


root = tempfile.TemporaryDirectory()
folder = P(root.name)
data = folder / "data"
data.mkdir()
for i in range(4):
    (data / f"{i}.txt").write_text(
        "".join(
            f"{j} service-{i} {'ERROR' if j % 17 == 0 else 'OK'} request complete\n"
            for j in range(200)
        )
    )
rows = [f"10.0000/synth-{i % 600},{2020 + i % 6}" for i in range(1000)]
(data / "papers.csv").write_text("\n".join(rows))
args = [str(fs), str(data)]
cfg = folder / "fs.toml"
cfg.write_text(
    f'[servers.fs]\ntransport="stdio"\ncommand={json.dumps(node)}\nargs={json.dumps(args)}\n'
)
cases = {
    "logs": (
        """const v=[];for(let i=0;i<4;i++){const r=await fs.read_text_file({path:i+'.txt'});v.push(r.content[0].text.split("ERROR").length-1)}return {v}""",
        """v=[]
for i in range(4):
    r=await tools["read_text_file"](path=str(i)+".txt")
    v.append(r.count("ERROR"))""",
        [12] * 4,
    ),
    "papers": (
        r"""const r=await fs.read_text_file({path:"papers.csv"});const v=Array(6).fill(0),seen=new Set();for(const line of r.content[0].text.split("\n")){const [doi,y]=line.split(",");if(!seen.has(doi)){seen.add(doi);v[+y-2020]++}}return {v}""",
        r"""r=await tools["read_text_file"](path="papers.csv")
seen=set()
v=[0]*6
for line in r.splitlines():
    doi,y=line.split(",")
    if doi not in seen:
        seen.add(doi)
        v[int(y)-2020]+=1""",
        [100] * 6,
    ),
    "compute": (
        """let v=0;for(let i=0;i<10000;i++)v+=i%10;return {v}""",
        "v=sum(i%10 for i in range(10000))",
        45000,
    ),
}


class Client:
    def __init__(self, b):
        self.b = b
        env = {
            k: os.environ[k]
            for k in (
                "PATH",
                "HOME",
                "LANG",
                "XDG_RUNTIME_DIR",
                "DBUS_SESSION_BUS_ADDRESS",
            )
            if k in os.environ
        }
        env.update(
            CODEMODE_BACKEND=b,
            CODEMODE_SERVERS=json.dumps(
                [dict(name="fs", type="stdio", command=node, args=args)]
            ),
            CODEMODE_TIMEOUT="25",
        )
        cmd = (
            [shutil.which("cmcp"), "--config", str(cfg), "serve"]
            if b == "cmcp"
            else [str(lite / ".venv/bin/python"), str(lite / "server.py")]
        )
        self.p = sp.Popen(
            cmd,
            env=env,
            cwd=data,
            stdin=sp.PIPE,
            stdout=sp.PIPE,
            text=True,
            stderr=open(b + ".log", "a"),
        )

    def rpc(self, m, p, idx=1):
        d = dict(jsonrpc="2.0", method=m, params=p)
        if idx:
            d["id"] = idx
        print(json.dumps(d), file=self.p.stdin, flush=True)
        if not idx:
            return
        while select.select([self.p.stdout], [], [], 40)[0]:
            line = self.p.stdout.readline()
            if not line:
                raise RuntimeError("server closed")
            r = json.loads(line)
            if r.get("id") == idx:
                if "error" in r:
                    raise RuntimeError(str(r["error"])[:300])
                return r["result"]
        raise TimeoutError(m)

    def init(self):
        self.rpc(
            "initialize",
            dict(
                protocolVersion="2025-06-18",
                capabilities={},
                clientInfo=dict(name="bench", version="1"),
            ),
        )
        self.rpc("notifications/initialized", {}, 0)
        return tok(self.rpc("tools/list", {})["tools"])

    def call(self, key):
        js, py, expected = cases[key]
        if self.b == "cmcp":
            req = dict(name="execute", arguments=dict(code=js))
        else:
            code = (
                py + '\nprint(json.dumps({"v":v}))'
                if self.b == "podman"
                else "async def main():\n"
                + textwrap.indent(py + '\nreturn {"v":v}', "    ")
            )
            req = dict(name="run_python", arguments=dict(code=code, servers=["fs"]))
        start = now()
        r = self.rpc("tools/call", req, 2)
        ms = now() - start
        s = r["content"][0]["text"]
        if r.get("isError"):
            raise RuntimeError(s[:300])
        out = json.loads(s)
        if self.b != "cmcp":
            if not out.get("success"):
                raise RuntimeError(str(out)[:450])
            assert self.b in out["backend"], out
            out = out["output"]
        assert out == dict(v=expected), str(out)[:200]
        return [round(ms, 3), tok([req, s])]

    def close(self):
        # Let the final ephemeral Node runner exit before closing the MCP session.
        if self.b == "pyodide-wasm":
            time.sleep(0.5)
        self.p.stdin.close()
        try:
            self.p.wait(5)
        except sp.TimeoutExpired:
            self.p.terminate()
            self.p.wait(5)


if __name__ == "__main__":
    import sys

    n = int(sys.argv[1])
    allres = {}

    with contextlib.ExitStack() as stack:
        clients = {}
        for b in sys.argv[2:]:
            try:
                t = now()
                c = Client(b)
                stack.callback(c.close)
                size = c.init()
                ready = now() - t
                cold = c.call("logs")
                first = now() - t
                warm = [c.call(k) for k in cases]
                print(b, size, round(ready), round(first), warm, flush=True)
                allres[b] = dict(
                    schema=size,
                    init_ms=round(ready, 3),
                    first_result_ms=round(first, 3),
                    samples={k: [] for k in cases},
                )
                clients[b] = c
            except Exception as e:
                print("FAILED", b, repr(e)[:500], flush=True)
        if len(clients) != len(sys.argv[2:]):
            raise RuntimeError("Backend failed validation")
        for i in range(n):
            names = list(clients)
            for k in cases:
                for b in names[i % len(names) :] + names[: i % len(names)]:
                    allres[b]["samples"][k].append(clients[b].call(k))
            P("samples.json").write_text(json.dumps(allres, indent=2))
            if i % 5 == 4:
                print(i + 1, flush=True)
    for b, d in allres.items():
        for k, v in d["samples"].items():
            if v:
                ts, nt = zip(*v)
                print(
                    b,
                    k,
                    round(statistics.median(ts), 3),
                    sorted(ts)[math.ceil(n * 0.95) - 1],
                    statistics.median(nt),
                )
