"""データリネージのリモート MCP サーバーを直接呼び、リンクを1行ずつ表示する

GCP_PROJECT=<プロジェクトID> python lineage.py search <データセット.テーブル> [--column 列] [--upstream] [--process]
GCP_PROJECT=<プロジェクトID> python lineage.py runs <プロセス名> [--endpoint global]
GCP_PROJECT=<プロジェクトID> python lineage.py tools
"""

import argparse
import json
import os
import subprocess
import urllib.error
import urllib.request

PROJECT = os.environ["GCP_PROJECT"]
LOCATION = "asia-northeast1"


def call(method, params, endpoint=LOCATION, headers=None):
    host = "datalineage.googleapis.com" if endpoint == "global" else f"{endpoint}-datalineage.googleapis.com"
    token = subprocess.check_output(["gcloud", "auth", "print-access-token"], text=True).strip()
    req = urllib.request.Request(
        f"https://{host}/mcp",
        data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode(),
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "Authorization": f"Bearer {token}",
            "x-goog-user-project": PROJECT,
            **(headers or {}),
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as res:
            return json.load(res)
    except urllib.error.HTTPError as e:
        return {"http_error": e.code, "body": e.read().decode()}


def tool(name, arguments, **kwargs):
    res = call("tools/call", {"name": name, "arguments": arguments}, **kwargs)
    if "result" not in res or res["result"].get("isError"):
        raise SystemExit(json.dumps(res, ensure_ascii=False, indent=2))
    result = res["result"]
    # search_lineage の content は depth ごとに分かれて返る
    return [json.loads(c["text"]) for c in result.get("content", []) if c.get("type") == "text"]


def entity(e):
    name = e["fullyQualifiedName"].removeprefix(f"bigquery:{PROJECT}.")
    return name + (f"[{'.'.join(e['field'])}]" if e.get("field") else "")


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("tools")
    s = sub.add_parser("search")
    s.add_argument("table")
    s.add_argument("--column")
    s.add_argument("--upstream", action="store_true")
    s.add_argument("--process", action="store_true")
    s.add_argument("--json", action="store_true")
    r = sub.add_parser("runs")
    r.add_argument("process")
    r.add_argument("--endpoint", default=LOCATION)
    args = parser.parse_args()

    if args.cmd == "tools":
        for t in call("tools/list", {})["result"]["tools"]:
            print(t["name"], json.dumps(t.get("annotations", {})))
        return
    if args.cmd == "runs":
        res = tool("list_runs", {"parent": args.process}, endpoint=args.endpoint)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return

    root = {"fullyQualifiedName": f"bigquery:{PROJECT}.{args.table}"}
    if args.column:
        root["field"] = [args.column]
    arguments = {
        "parent": f"projects/{PROJECT}/locations/{LOCATION}",
        "locations": [LOCATION],
        "direction": "UPSTREAM" if args.upstream else "DOWNSTREAM",
        "rootCriteria": {"entities": {"entities": [root]}},
    }
    headers = {}
    if args.process:
        arguments["limits"] = {"maxProcessPerLink": 5}
        headers["X-Goog-FieldMask"] = "links,links.processes.process,unreachable"
    res = tool("search_lineage", arguments, headers=headers)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return
    links = [link for chunk in res for link in chunk.get("links", [])]
    for link in links:
        kinds = ",".join(d.get("dependencyType", "") for d in link.get("dependencyInfo", []))
        print(link["depth"], entity(link["source"]), "->", entity(link["target"]), kinds)
        for p in link.get("processes", []):
            print("    origin:", json.dumps(p["process"].get("origin", {}), ensure_ascii=False))
            print("    process:", p["process"]["name"])
    print(f"{len(links)} links")


if __name__ == "__main__":
    main()
