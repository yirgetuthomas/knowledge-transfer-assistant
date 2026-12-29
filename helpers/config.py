"""Loads your keys from .env and your choices from settings.toml.

You don't need to change this file.

Keys and model names live in .env (in your dev container) or in the app's
secrets (once it is deployed). Run `python setup_check.py` to set them.
Everything else you can change lives in settings.toml.
"""

import os
import sys
import tomllib
from pathlib import Path
from types import SimpleNamespace

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

try:
    with open(ROOT / "settings.toml", "rb") as file:
        settings = SimpleNamespace(**tomllib.load(file))
except tomllib.TOMLDecodeError as problem:
    sys.exit(f"❌ settings.toml has a typing mistake: {problem}\n"
             '   Text values need "double quotes", and a list needs [square brackets].')


def env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


LLM_API_KEY = env("LLM_API_KEY")
LLM_BASE_URL = env("LLM_BASE_URL")
LLM_MODEL = env("LLM_MODEL")

# Embeddings can come from a different provider than the chat model.
# When these are blank, the chat provider's key and address are used.
EMBED_API_KEY = env("EMBED_API_KEY") or LLM_API_KEY
EMBED_BASE_URL = env("EMBED_BASE_URL") or LLM_BASE_URL
EMBED_MODEL = env("EMBED_MODEL")

# Only needed if search_improved uses a reranker. It uses the chat
# provider's key and address. Not every provider has a reranker.
RERANK_MODEL = env("RERANK_MODEL")

# The model that scores answers in Milestone 4. It uses the chat
# provider's key and address. When it is blank, the chat model is used.
JUDGE_MODEL = env("JUDGE_MODEL") or LLM_MODEL

PINECONE_API_KEY = env("PINECONE_API_KEY")
PINECONE_INDEX = env("PINECONE_INDEX", "document-assistant")


def missing_values() -> list[str]:
    """The names of any required values that are not set."""
    required = {
        "LLM_API_KEY": LLM_API_KEY, "LLM_BASE_URL": LLM_BASE_URL, "LLM_MODEL": LLM_MODEL,
        "EMBED_MODEL": EMBED_MODEL, "PINECONE_API_KEY": PINECONE_API_KEY,
    }
    return [name for name, value in required.items() if not value]


def require_setup() -> None:
    """Stop with a clear message if any key or model name is missing."""
    missing = missing_values()
    if missing:
        sys.exit(f"❌ Missing from .env: {', '.join(missing)}\n   Run: python setup_check.py")


def settings_summary() -> str:
    """The choices behind one test run, as one line for the results table."""
    # Previous version, kept for reference:
    # return (f"chunk_size={settings.chunk_size} top_k={settings.top_k} search_mode={settings.search_mode} "
    #         f"pages_to_read_with_model={len(settings.pages_to_read_with_model)} llm={LLM_MODEL} embed={EMBED_MODEL} judge={JUDGE_MODEL}")
    # Why changed: record keyword_weight too, so each results.csv row shows which
    # hybrid-merge weight produced it.
    return (f"chunk_size={settings.chunk_size} top_k={settings.top_k} search_mode={settings.search_mode} "
            f"keyword_weight={settings.keyword_weight} "
            f"pages_to_read_with_model={len(settings.pages_to_read_with_model)} llm={LLM_MODEL} embed={EMBED_MODEL} judge={JUDGE_MODEL}")
