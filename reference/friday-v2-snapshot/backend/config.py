import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()

# Placeholder values ("your-gemini-key" and the like) are not real keys.
_PLACEHOLDERS = {"your-gemini-key", "your-api-key", "your-key", "changeme", "xxx"}


def clean_key(value: str | None) -> str:
    v = (value or "").strip().strip('"').strip("'")
    return "" if v.lower() in _PLACEHOLDERS or v.lower().startswith("your-") else v


@dataclass(frozen=True)
class Config:
    neo4j_uri: str
    neo4j_user: str
    neo4j_password: str
    neo4j_database: str
    embed_model: str
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.1-flash-lite"
    mongodb_uri: str = ""      # optional: uploads + chat history (files otherwise)
    mongodb_db: str = "friday"
    redis_url: str = ""        # optional: answer cache + rate limits (memory otherwise)

    @property
    def has_neo4j(self) -> bool:
        return bool(self.neo4j_uri and self.neo4j_password)


def get_config(reload: bool = False) -> Config:
    if reload:  # pick up edits to .env without restarting the server
        load_dotenv(override=True)
    return Config(
        neo4j_uri=os.getenv("NEO4J_URI", ""),
        neo4j_user=os.getenv("NEO4J_USERNAME", "neo4j"),
        neo4j_password=os.getenv("NEO4J_PASSWORD", ""),
        neo4j_database=os.getenv("NEO4J_DATABASE", "neo4j"),
        embed_model=os.getenv("EMBED_MODEL", "intfloat/multilingual-e5-small"),
        # GOOGLE_API_KEY is accepted too, because that is the name Google's own docs use.
        gemini_api_key=clean_key(os.getenv("GEMINI_API_KEY")) or clean_key(os.getenv("GOOGLE_API_KEY")),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite"),
        mongodb_uri=os.getenv("MONGODB_URI", "").strip(),
        mongodb_db=os.getenv("MONGODB_DB", "friday").strip() or "friday",
        redis_url=os.getenv("REDIS_URL", "").strip(),
    )
