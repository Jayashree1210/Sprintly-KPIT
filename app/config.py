"""Application settings for SprintFlow."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _default_database_url() -> str:
    database_path = (BASE_DIR / "sprintflow.db").as_posix()
    return f"sqlite:///{database_path}"


@dataclass(frozen=True)
class Settings:
    """Runtime settings loaded from the environment, with local defaults."""

    app_name: str = os.getenv("APP_NAME", "SprintFlow")
    database_url: str = os.getenv("DATABASE_URL", _default_database_url())


settings = Settings()
