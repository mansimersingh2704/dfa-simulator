"""
Application Configuration
=========================
Defines environment-driven limits and settings for the DFA Simulator.
"""

from __future__ import annotations

import os


def _load_env_file() -> None:
    """Loads key-value pairs from .env into os.environ if not already present."""
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    if os.path.isfile(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, val = line.split("=", 1)
                    key, val = key.strip(), val.strip().strip("\"'")
                    if key and key not in os.environ:
                        os.environ[key] = val


_load_env_file()


class Config:
    # Automata and input scalability constraints
    MAX_STATES: int = int(os.environ.get("MAX_STATES", 100))
    MAX_ALPHABET: int = int(os.environ.get("MAX_ALPHABET", 50))
    MAX_INPUT_LENGTH: int = int(os.environ.get("MAX_INPUT_LENGTH", 100_000))
    MAX_CONTENT_LENGTH: int = int(os.environ.get("MAX_CONTENT_LENGTH", 10 * 1024 * 1024))  # 10 MB

    # Flask & Server
    SECRET_KEY: str = os.environ.get("SECRET_KEY", "dfa-simulator-insecure-dev-key")
    TESTING: bool = False

    # AI & Groq API
    GROQ_API_KEY: str = os.environ.get("GROQ_API_KEY", "")
    GROQ_API_URL: str = os.environ.get("GROQ_API_URL", "https://api.groq.com/openai/v1/chat/completions")
    GROQ_MODEL: str = os.environ.get("GROQ_MODEL", "qwen/qwen3.8-27b")

    # Rate Limiting & Caching
    RATELIMIT_ENABLED: bool = os.environ.get("RATELIMIT_ENABLED", "true").lower() in ("1", "true", "yes")
    RATELIMIT_STORAGE_URI: str = os.environ.get("RATELIMIT_STORAGE_URI", "memory://")
    AI_RATE_LIMIT: str = os.environ.get("AI_RATE_LIMIT", "20/minute")
    AI_CACHE_TTL: int = int(os.environ.get("AI_CACHE_TTL", 3600))  # 1 hour default


class TestConfig(Config):
    TESTING: bool = True
    RATELIMIT_ENABLED: bool = False
    MAX_INPUT_LENGTH: int = 100_000
