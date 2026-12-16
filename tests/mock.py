"""Offline fixture for the five optional wire contracts."""

from mcp.server.fastmcp import FastMCP

app = FastMCP("test-fixture", log_level="ERROR")


@app.tool(name="exec", structured_output=False)
def body(code: str):
    return "tmustier:" + code


@app.tool(structured_output=False)
def execute_script(script: str):
    return "mcg:" + script


@app.tool(structured_output=False)
def execute(code: str):
    return "acoyfellow:" + code


@app.tool(structured_output=False)
def execute_code(code: str):
    return "jx:" + code


@app.tool(name="code", structured_output=False)
def worker(code: str):
    return "cloudflare:" + code


app.run()
