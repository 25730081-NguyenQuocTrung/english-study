from datetime import UTC, datetime

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def utcnow() -> datetime:
    """Naive UTC timestamp (SQLite stores datetimes without timezone)."""
    return datetime.now(UTC).replace(tzinfo=None)


class Deck(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, unique=True)
    description = db.Column(db.Text, default="")
    cards = db.relationship(
        "Card", back_populates="deck", cascade="all, delete-orphan", lazy="dynamic"
    )

    def due_count(self, now: datetime | None = None) -> int:
        return self.cards.filter(Card.due <= (now or utcnow())).count()


class Card(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    deck_id = db.Column(db.Integer, db.ForeignKey("deck.id"), nullable=False, index=True)
    word = db.Column(db.String(200), nullable=False)
    meaning = db.Column(db.String(500), nullable=False)
    phonetic = db.Column(db.String(200), default="")
    example = db.Column(db.Text, default="")

    # Spaced-repetition state (see srs.py)
    ease = db.Column(db.Float, nullable=False, default=2.5)
    interval_days = db.Column(db.Integer, nullable=False, default=0)
    repetitions = db.Column(db.Integer, nullable=False, default=0)
    due = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)

    deck = db.relationship("Deck", back_populates="cards")
