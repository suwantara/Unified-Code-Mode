from bench import Client, textwrap

for b in ["podman", "pyodide-wasm"]:
    c = Client(b)
    try:
        c.init()
        for code in [
            """import statistics
v={'median':statistics.median([1,3,5])}
for pkg in ['pandas','numpy']:
    try:
        if pkg=='pandas':import pandas
        else:import numpy
        v[pkg]=True
    except ImportError:v[pkg]=False
globals()['seen_before']=True""",
            "v=globals().get('seen_before',False)",
        ]:
            code = (
                code + '\nprint(json.dumps({"v":v}))'
                if b == "podman"
                else "async def main():\n"
                + textwrap.indent(code + '\nreturn {"v":v}', "    ")
            )
            print(
                b,
                c.rpc(
                    "tools/call",
                    dict(name="run_python", arguments=dict(code=code, servers=["fs"])),
                    2,
                )["content"][0]["text"][:400],
                flush=True,
            )
    finally:
        c.close()
