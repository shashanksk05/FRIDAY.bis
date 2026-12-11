import hashlib
import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import dotenv_values

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_ENV_FILE = REPO_ROOT / ".env"

REQUIRED_KEYS = ("GEMINI_API_KEY", "NEO4J_PASSWORD")
DEFAULTS = {
    "NEO4J_URI": "bolt://127.0.0.1:7687",
    "NEO4J_USER": "neo4j",
}
# The one setting the environment may override: the Neo4j address, which differs inside Docker
# (bolt://neo4j:7687 on the compose network). Not a secret; the key and password come from .env only.
URI_OVERRIDE = "FRIDAY_NEO4J_URI"
# v2 silently fell back to a GOOGLE_API_KEY set in the OS environment; v3 never reads these.
IGNORED_ENV_VARS = ("GOOGLE_API_KEY", "GEMINI_API_KEY")


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class Settings:
    env_file: Path
    gemini_api_key: str = field(repr=False)
    neo4j_uri: str
    neo4j_user: str
    neo4j_password: str = field(repr=False)
    ignored_env_vars: tuple[str, ...] = ()

    def report(self) -> dict[str, str]:
        """Where each setting came from, safe to print or trace: secrets appear only as fingerprints."""
        return {
            "env_file": str(self.env_file),
            "GEMINI_API_KEY": f"set from .env (fingerprint {fingerprint(self.gemini_api_key)})",
            "NEO4J_URI": self.neo4j_uri + (f" (from {URI_OVERRIDE})" if os.environ.get(URI_OVERRIDE) else ""),
            "NEO4J_USER": self.neo4j_user,
            "NEO4J_PASSWORD": "set from .env",
            "ignored_os_env_vars": ", ".join(self.ignored_env_vars) or "none",
        }


def fingerprint(secret: str) -> str:
    return hashlib.sha256(secret.encode()).hexdigest()[:8]


def load_settings(env_file: Path = DEFAULT_ENV_FILE) -> Settings:
    if not env_file.is_file():
        raise ConfigError(f"No .env file at {env_file}. Copy .env.example to .env and fill it in.")

    values = {k: (v or "").strip() for k, v in dotenv_values(env_file).items()}
    missing = [k for k in REQUIRED_KEYS if not values.get(k)]
    if missing:
        raise ConfigError(f"Missing in {env_file}: {', '.join(missing)}")

    return Settings(
        env_file=env_file,
        gemini_api_key=values["GEMINI_API_KEY"],
        neo4j_uri=os.environ.get(URI_OVERRIDE) or values.get("NEO4J_URI") or DEFAULTS["NEO4J_URI"],
        neo4j_user=values.get("NEO4J_USER") or DEFAULTS["NEO4J_USER"],
        neo4j_password=values["NEO4J_PASSWORD"],
        ignored_env_vars=tuple(v for v in IGNORED_ENV_VARS if os.environ.get(v)),
    )
