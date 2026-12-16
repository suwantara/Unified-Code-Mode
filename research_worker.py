"""Small stdio MCP front end inside Bubblewrap. No API tokens."""

import json
import socket
import sys

server = sys.argv[1]
catalog = json.load(open("/app/research.json"))[server]
names = {item["name"] for item in catalog}


def respond(msg):
    method = msg["method"]
    if method == "initialize":
        return dict(
            protocolVersion=msg["params"]["protocolVersion"],
            capabilities={"tools": {}},
            serverInfo={"name": server, "version": "1"},
        )
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": catalog}
    if method != "tools/call":
        raise ValueError()
    params = msg["params"]
    if params["name"] not in names:
        raise ValueError()
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.settimeout(43)
        client.connect("/bridge/rpc")
        client.sendall(
            json.dumps([server, params["name"], params.get("arguments", {})]).encode()
            + b"\n"
        )
        return json.loads(client.makefile("rb").readline(1_000_002))


for line in sys.stdin:
    request = json.loads(line)
    if "id" not in request:
        continue
    reply = {"id": request["id"], "jsonrpc": "2.0"}
    try:
        reply["result"] = respond(request)
    except Exception:
        reply["error"] = {
            "code": -32602,
            "message": "Research request unavailable or denied",
        }
    print(json.dumps(reply), flush=True)
