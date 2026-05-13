"""LangChain SQLite cache setup for TalentIQ."""

from pathlib import Path


def setup_cache() -> None:
    """Initialise the LangChain SQLite cache. Call once at app startup."""
    try:
        from langchain_community.cache import SQLiteCache
        from langchain.globals import set_llm_cache

        db_path = str(Path(".langchain.db").resolve())
        set_llm_cache(SQLiteCache(database_path=db_path))
        print(f"[Cache] LangChain SQLite cache active at: {db_path}")
    except ImportError:
        print(
            "[Cache] Warning: langchain_community not installed — cache disabled."
        )
