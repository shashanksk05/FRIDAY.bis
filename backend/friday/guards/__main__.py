import argparse
import json
import sys


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m friday.guards", description="Run the guards on one question.")
    parser.add_argument("question")
    args = parser.parse_args()
    from friday.guards.run import Guards

    res = Guards().run(args.question)
    print(f"verdict {res.verdict}  allowed {res.allowed}")
    if res.message:
        print(f"message: {res.message}")
    print(f"text seen by later steps: {res.text}")
    print(json.dumps(res.details, indent=2, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
