"""SubnetScope CLI: snapshot | report | serve"""
import argparse, json, os, sys
from .chain import fetch_snapshot
from .score import rank

SNAP = "snapshot.json"

def _load_or_fetch(args):
    if not args.refresh and os.path.exists(SNAP):
        return json.load(open(SNAP))
    print("Fetching live snapshot from Finney RPC...", file=sys.stderr)
    snap = fetch_snapshot()
    json.dump(snap, open(SNAP, "w"))
    return snap

def main():
    p = argparse.ArgumentParser(prog="subnetscope")
    p.add_argument("cmd", choices=["snapshot", "report", "serve"])
    p.add_argument("--refresh", action="store_true")
    p.add_argument("--top", type=int, default=20)
    p.add_argument("--port", type=int, default=8787)
    args = p.parse_args()
    snap = _load_or_fetch(args)
    rows = rank(snap)
    if args.cmd == "snapshot":
        print(f"block {snap['block']}  subnets {len(rows)}  -> {SNAP}")
    elif args.cmd == "report":
        print(f"{'SN':>4} {'name':<22} {'score':>5}  flags")
        for r in rows[:args.top]:
            print(f"{r['netuid']:>4} {r['name'][:22]:<22} {r['score']:>5}  {'; '.join(r['flags']) or '-'}")
        print("\nLowest scoring:")
        for r in rows[-10:]:
            print(f"{r['netuid']:>4} {r['name'][:22]:<22} {r['score']:>5}  {'; '.join(r['flags']) or '-'}")
    elif args.cmd == "serve":
        import http.server, functools
        json.dump({"block": snap["block"], "rows": rows}, open("web/data.json", "w"))
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory="web")
        print(f"Dashboard: http://localhost:{args.port}")
        http.server.HTTPServer(("127.0.0.1", args.port), handler).serve_forever()

if __name__ == "__main__":
    main()
