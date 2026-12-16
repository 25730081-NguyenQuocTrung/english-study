import csv
import io
from importlib import resources

from sqlalchemy import text

from .models import Card, Deck, db

SAMPLE_DECK_NAME = "Từ vựng cơ bản"

# SQLite's PRAGMA user_version marks that first-run setup already happened,
# so deleting every deck does not bring the sample deck back.
SEEDED_VERSION = 1


def import_csv(deck: Deck, text_: str) -> int:
    """Add cards from CSV text with header: word,meaning[,phonetic,example]."""
    count = 0
    for row in csv.DictReader(io.StringIO(text_)):
        word = (row.get("word") or "").strip()
        meaning = (row.get("meaning") or "").strip()
        if not word or not meaning:
            continue
        db.session.add(
            Card(
                deck=deck,
                word=word,
                meaning=meaning,
                phonetic=(row.get("phonetic") or "").strip(),
                example=(row.get("example") or "").strip(),
            )
        )
        count += 1
    return count


def seed_sample_deck_once() -> None:
    version = db.session.execute(text("PRAGMA user_version")).scalar()
    if version >= SEEDED_VERSION:
        return
    # Databases created before the marker existed already have their decks.
    if db.session.query(Deck.id).first() is None:
        deck = Deck(name=SAMPLE_DECK_NAME, description="20 từ thông dụng để bắt đầu")
        db.session.add(deck)
        csv_text = (
            resources.files("english_study.data").joinpath("sample_words.csv").read_text("utf-8")
        )
        import_csv(deck, csv_text)
    db.session.execute(text(f"PRAGMA user_version = {SEEDED_VERSION}"))
    db.session.commit()
