import os

import pytest

from friday.config.settings import ConfigError, fingerprint, load_settings

KEY = "AIza-test-key-not-real-1234567890"


def write_env(tmp_path, text):
    path = tmp_path / ".env"
    path.write_text(text)
    return path


def test_missing_file(tmp_path):
    with pytest.raises(ConfigError, match="No .env file"):
        load_settings(tmp_path / ".env")


def test_missing_required_keys(tmp_path):
    env = write_env(tmp_path, "GEMINI_API_KEY=\nNEO4J_URI=bolt://x:7687\n")
    with pytest.raises(ConfigError, match="GEMINI_API_KEY, NEO4J_PASSWORD"):
        load_settings(env)


def test_defaults_applied(tmp_path):
    s = load_settings(write_env(tmp_path, f"GEMINI_API_KEY={KEY}\nNEO4J_PASSWORD=pw\n"))
    assert s.neo4j_uri == "bolt://127.0.0.1:7687"
    assert s.neo4j_user == "neo4j"


def test_os_environment_is_ignored(tmp_path, monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY", "from-shell")
    monkeypatch.setenv("GEMINI_API_KEY", "also-from-shell")
    s = load_settings(write_env(tmp_path, f"GEMINI_API_KEY={KEY}\nNEO4J_PASSWORD=pw\n"))
    assert s.gemini_api_key == KEY
    assert s.ignored_env_vars == ("GOOGLE_API_KEY", "GEMINI_API_KEY")


def test_loading_does_not_modify_os_environment(tmp_path, monkeypatch):
    monkeypatch.delenv("NEO4J_PASSWORD", raising=False)
    load_settings(write_env(tmp_path, f"GEMINI_API_KEY={KEY}\nNEO4J_PASSWORD=pw\n"))
    assert "NEO4J_PASSWORD" not in os.environ


def test_secrets_never_in_repr_or_report(tmp_path):
    s = load_settings(write_env(tmp_path, f"GEMINI_API_KEY={KEY}\nNEO4J_PASSWORD=s3cret\n"))
    text = repr(s) + str(s.report())
    assert KEY not in text
    assert "s3cret" not in text
    assert fingerprint(KEY) in s.report()["GEMINI_API_KEY"]
