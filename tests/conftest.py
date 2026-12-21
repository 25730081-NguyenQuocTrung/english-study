import os

import pytest
from sqlalchemy import make_url

from english_study import create_app
from english_study.models import Deck, db
from english_study.seed import import_csv

CSV = """word,meaning,phonetic,example
apple,quả táo,,I eat an apple.
book,quyển sách,,
cat,con mèo,,
dog,con chó,,
egg,quả trứng,,
"""


def _test_database_uri() -> str:
    """In-memory SQLite, or the MySQL database in TEST_DATABASE_URL."""
    uri = os.environ.get("TEST_DATABASE_URL")
    if not uri:
        return "sqlite:///:memory:"
    # Tests drop every table, so never let them near a real database.
    if not (make_url(uri).database or "").endswith("_test"):
        pytest.exit("TEST_DATABASE_URL phải trỏ tới database có tên kết thúc bằng _test")
    return uri


@pytest.fixture
def app():
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": _test_database_uri()})
    with app.app_context():
        db.drop_all()  # leftovers of an interrupted run
        db.create_all()
        deck = Deck(name="Test")
        db.session.add(deck)
        import_csv(deck, CSV)
        db.session.commit()
        yield app
        db.session.remove()  # release locks, or MySQL blocks DROP TABLE
        db.drop_all()
        db.engine.dispose()


@pytest.fixture
def client(app):
    return app.test_client()
