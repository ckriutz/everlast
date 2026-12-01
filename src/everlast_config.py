import os
from pathlib import Path

from dotenv import dotenv_values


REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
for name, value in dotenv_values(REPOSITORY_ROOT / ".env").items():
    if value:
        os.environ.setdefault(name, value)


def require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value
