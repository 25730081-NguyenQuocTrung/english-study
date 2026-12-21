import csv
import io
from importlib import resources

from .models import AppMeta, Card, Deck, db

SAMPLE_DECK_NAME = "Từ vựng cơ bản"

# This row in app_meta marks that first-run setup already happened,
# so deleting every deck does not bring the sample deck back.
SEEDED_KEY = "sample_deck_seeded"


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
    if db.session.get(AppMeta, SEEDED_KEY) is not None:
        return
    # Databases created before the marker existed already have their decks.
    if db.session.query(Deck.id).first() is None:
        deck = Deck(name=SAMPLE_DECK_NAME, description="20 từ thông dụng để bắt đầu")
        db.session.add(deck)
        csv_text = (
            resources.files("english_study.data").joinpath("sample_words.csv").read_text("utf-8")
        )
        import_csv(deck, csv_text)
    db.session.add(AppMeta(name=SEEDED_KEY, value="1"))
    db.session.commit()
