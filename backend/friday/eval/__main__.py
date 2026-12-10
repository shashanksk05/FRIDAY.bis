import argparse
import sys
from collections import Counter

from friday.eval.golden import GOLDEN, check_golden, load_golden, review_sheet
from friday.preprocess.parts import load_tables


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m friday.eval", description="Golden question set.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check", help="check that every answer key is grounded in the dataset")
    args = parser.parse_args()

    if args.cmd == "check":
        golden = load_golden()
        errors, warnings = check_golden(golden, load_tables())
        for e in errors:
            print(f"ERROR {e}")
        for w in warnings:
            print(f"WARN  {w}")
        qs = golden["questions"]
        by_cat = Counter(q["category"] for q in qs)
        by_intent = Counter(q["intent"] for q in qs)
        print(f"\n{len(qs)} questions  categories {dict(by_cat)}\nintents {dict(by_intent)}")
        print(f"{len(errors)} errors, {len(warnings)} warnings")
        sheet = GOLDEN.parent / "golden-review.md"
        sheet.write_text(review_sheet(golden))
        print(f"review sheet: {sheet}")
        return 1 if errors else 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
