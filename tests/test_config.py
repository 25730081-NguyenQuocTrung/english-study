from english_study.config import default_database_uri

MYSQL_URL = "mysql+pymysql://user:secret@127.0.0.1:3306/english_study?charset=utf8mb4"


def test_uses_sqlite_file_by_default(monkeypatch, tmp_path):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("ENGLISH_STUDY_DB", str(tmp_path / "study.db"))
    uri = default_database_uri()
    assert uri.startswith("sqlite:///")
    assert uri.endswith("study.db")


def test_database_url_wins_over_sqlite_file(monkeypatch, tmp_path):
    monkeypatch.setenv("ENGLISH_STUDY_DB", str(tmp_path / "study.db"))
    monkeypatch.setenv("DATABASE_URL", MYSQL_URL)
    assert default_database_uri() == MYSQL_URL


def test_empty_database_url_means_sqlite(monkeypatch, tmp_path):
    monkeypatch.setenv("ENGLISH_STUDY_DB", str(tmp_path / "study.db"))
    monkeypatch.setenv("DATABASE_URL", "")
    assert default_database_uri().startswith("sqlite:///")
