"""Check the default Docker command in a disposable, offline container."""
import json
import subprocess
import sys
from pathlib import Path


def check(command):
    revision = "2025-11-25"
    version = json.loads((Path(__file__).resolve().parents[1] / "server.json").read_text())["version"]
    requests = [
        {"id": 1, "method": "initialize", "params": {"protocolVersion": revision, "capabilities": {},
                                                     "clientInfo": {"name": "image-check", "version": "1"}}},
        {"method": "notifications/initialized"},
        {"id": 2, "method": "tools/list"},
        {"id": 3, "method": "tools/call", "params": {"name": "khudi_init", "arguments": {}}},
        {"id": 4, "method": "tools/call", "params": {"name": "khudi_status", "arguments": {}}},
    ]
    lines = "".join(json.dumps({"jsonrpc": "2.0", **request}) + "\n" for request in requests)
    output = subprocess.run(command, input=lines, stdout=subprocess.PIPE, text=True, check=True, timeout=45)
    replies = [json.loads(line) for line in output.stdout.splitlines()]
    assert [r["id"] for r in replies] == [1, 2, 3, 4], replies
    hello, listing, setup, status = (r["result"] for r in replies)
    assert hello["serverInfo"] == {"name": "khudi", "version": version}, hello
    assert hello["protocolVersion"] == revision, hello
    tools = {t["name"] for t in listing["tools"]}
    assert {"khudi_init", "khudi_hydrate", "khudi_append", "khudi_status"} <= tools, tools
    assert not setup["isError"] and not status["isError"], (setup, status)
    print(f"Khudi {version}, MCP {revision}, {len(tools)} tools. Setup and status passed.")


if __name__ == "__main__":
    check(["docker", "run", "--rm", "--network=none", "-i", sys.argv[1]])
