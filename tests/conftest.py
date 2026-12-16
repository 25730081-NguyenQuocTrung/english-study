import pytest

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


@pytest.fixture
def app():
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"})
    with app.app_context():
        deck = Deck(name="Test")
        db.session.add(deck)
        import_csv(deck, CSV)
        db.session.commit()
        yield app


@pytest.fixture
def client(app):
    return app.test_client()
