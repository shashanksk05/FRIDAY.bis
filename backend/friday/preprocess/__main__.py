import argparse
import json
import sys
from pathlib import Path

from friday.preprocess.intake import EXTRACTED_DIR, RAW_DIR, extract, intake


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m friday.preprocess", description="Dataset preparation steps.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_in = sub.add_parser("intake", help="copy uploads into data/raw with clean names; write manifest.csv")
    p_in.add_argument("--from", dest="upload_dir", type=Path, required=True, help="folder holding the uploaded PDFs")

    p_ex = sub.add_parser("extract", help="per-page text into data/extracted; write coverage.csv")
    p_ex.add_argument("--all", action="store_true", help="also extract out-of-scope and superseded files")
    p_ex.add_argument("--only", help="one doc_id or manifest file path")

    p_pg = sub.add_parser("page", help="print one extracted page")
    p_pg.add_argument("name", help="extracted file stem, e.g. IS-269-2015")
    p_pg.add_argument("page", type=int)

    p_ck = sub.add_parser("check", help="validate one data/csv/<standard> folder and write its review sheet")
    p_ck.add_argument("folder", help="folder name under data/csv, e.g. IS-1786-2008")

    args = parser.parse_args()

    if args.cmd == "check":
        from friday.preprocess.crosscheck import CSV_DIR, check_folder

        folder = CSV_DIR / args.folder
        if not folder.is_dir():
            print(f"no such folder: {folder}", file=sys.stderr)
            return 1
        errors, checks, sheet = check_folder(folder)
        for e in errors:
            print(f"ERROR {e}")
        for c in checks:
            if c.status in ("not_found", "nearby"):
                print(f"{c.status:9} {c.row['id']}  ({c.detail})")
        counts = {s: sum(1 for c in checks if c.status == s) for s in ("found", "nearby", "not_found", "text")}
        print(f"\n{len(checks)} requirement rows {counts}; {len(errors)} structural errors\nreview sheet: {sheet}")
        return 1 if errors else 0

    if args.cmd == "intake":
        r = intake(args.upload_dir)
        print(f"copied {r.copied}, unchanged {r.unchanged}, skipped duplicates {len(r.skipped)}")
        for label, names in (("skipped", r.skipped), ("in seed, no file", r.missing), ("file, no seed row", r.unknown)):
            for n in names:
                print(f"  {label}: {n}")
        print(f"manifest: {RAW_DIR / 'manifest.csv'}")
        return 1 if r.missing or r.unknown else 0

    if args.cmd == "extract":
        rows = extract(include_skipped=args.all, only=args.only)
        print(f"{'file':58} {'pages':>5} {'ok':>4} {'dec':>4} {'noisy':>5} {'empty':>5}  watermarks")
        for c in rows:
            print(
                f"{c['file']:58} {c['pages']:>5} {c['ok']:>4} {c['decoded']:>4} {c['noisy']:>5} {c['empty']:>5}"
                f"  {c['watermarks_removed']}"
            )
        total = {k: sum(c[k] for c in rows) for k in ("pages", "ok", "decoded", "noisy", "empty")}
        print(f"\n{len(rows)} files, {total}")
        return 0

    path = EXTRACTED_DIR / f"{args.name}.jsonl"
    if not path.exists():
        print(f"no such file: {path}", file=sys.stderr)
        return 1
    for line in path.open():
        p = json.loads(line)
        if p["page"] == args.page:
            print(f"[{p['doc_id']} p.{p['page']} {p['quality']} wordlike={p['wordlike']}]\n{p['text']}")
            return 0
    print("no such page", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
