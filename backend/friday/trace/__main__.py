import argparse
import json
import sys
from pathlib import Path

from friday.trace.recorder import DEFAULT_TRACE_DIR, list_traces, load_trace


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m friday.trace", description="Inspect request traces.")
    parser.add_argument("--dir", type=Path, default=DEFAULT_TRACE_DIR)
    sub = parser.add_subparsers(dest="cmd", required=True)
    ls = sub.add_parser("list", help="newest traces first")
    ls.add_argument("-n", type=int, default=20)
    show = sub.add_parser("show", help="one trace, step by step")
    show.add_argument("trace_id", help="the id, or its first characters")
    show.add_argument("--json", action="store_true", help="print the raw JSON")
    args = parser.parse_args()

    if args.cmd == "list":
        for path in list_traces(args.dir)[: args.n]:
            t = json.loads(path.read_text())
            failed = any(s.get("status") == "error" for s in t["steps"])
            status = "ERROR" if failed else "ok"
            print(f"{t['id']}  {status:5}  {t['total_ms']:>9.1f} ms  {t.get('question') or ''}")
        return 0

    try:
        t = load_trace(args.trace_id, args.dir)
    except FileNotFoundError as e:
        print(e, file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(t, indent=2, ensure_ascii=False))
        return 0
    print(f"trace    {t['id']}\nstarted  {t['started_at']}\nquestion {t.get('question')}\n")
    for i, s in enumerate(t["steps"], 1):
        print(f"{i:2}. {s['name']:28} {s.get('status', '?'):5} {s.get('duration_ms', 0):>9.1f} ms")
        if s.get("error"):
            print(f"      error: {s['error']}")
    print(f"\ntotal {t['total_ms']:.1f} ms  (use --json for inputs and outputs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
