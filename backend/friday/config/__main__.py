import argparse
import sys
from pathlib import Path

from friday.config.settings import DEFAULT_ENV_FILE, ConfigError, load_settings


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="python -m friday.config",
        description="Show where FRIDAY's settings come from (secrets are never printed).",
    )
    parser.add_argument("--env-file", type=Path, default=DEFAULT_ENV_FILE)
    parser.add_argument("--ping-neo4j", action="store_true", help="also check Neo4j is reachable")
    args = parser.parse_args()

    try:
        settings = load_settings(args.env_file)
    except ConfigError as e:
        print(f"config error: {e}", file=sys.stderr)
        return 1

    for name, value in settings.report().items():
        print(f"{name:22} {value}")
    if settings.ignored_env_vars:
        print(
            f"note: {', '.join(settings.ignored_env_vars)} is set in your shell environment; "
            "FRIDAY ignores it and uses .env only.",
            file=sys.stderr,
        )

    if args.ping_neo4j:
        from neo4j import GraphDatabase
        from neo4j.exceptions import AuthError, ServiceUnavailable

        try:
            with GraphDatabase.driver(
                settings.neo4j_uri, auth=(settings.neo4j_user, settings.neo4j_password)
            ) as driver:
                driver.verify_connectivity()
        except (ServiceUnavailable, AuthError, OSError) as e:
            print(f"{'neo4j':22} UNREACHABLE: {type(e).__name__}: {e}", file=sys.stderr)
            return 2
        print(f"{'neo4j':22} reachable")
    return 0


if __name__ == "__main__":
    sys.exit(main())
