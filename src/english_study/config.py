"""Where the app keeps its data.

By default, a SQLite file in the per-OS data folder:
macOS:   ~/Library/Application Support/EnglishStudy/english_study.db
Windows: %LOCALAPPDATA%\\EnglishStudy\\english_study.db

Environment variables:
ENGLISH_STUDY_DB  another SQLite file path
DATABASE_URL      a full SQLAlchemy URL (e.g. MySQL); wins over the SQLite file
"""

import os
from pathlib import Path

from platformdirs import user_data_dir

APP_NAME = "EnglishStudy"


def database_path() -> Path:
    override = os.environ.get("ENGLISH_STUDY_DB")
    if override:
        path = Path(override).expanduser()
    else:
        path = Path(user_data_dir(APP_NAME, appauthor=False)) / "english_study.db"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def default_database_uri() -> str:
    url = os.environ.get("DATABASE_URL")
    if url:
        return url
    return f"sqlite:///{database_path().as_posix()}"
