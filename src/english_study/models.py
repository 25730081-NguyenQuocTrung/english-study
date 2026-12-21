from datetime import UTC, datetime

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.dialects import mysql

db = SQLAlchemy()

# MySQL's plain DATETIME rounds to whole seconds; fsp=6 keeps microseconds.
UtcDateTime = db.DateTime().with_variant(mysql.DATETIME(fsp=6), "mysql")

# as_ci: accents matter ("Má" != "Mã"), letter case does not ("Test" == "test").
MYSQL_TABLE = {
    "mysql_engine": "InnoDB",
    "mysql_charset": "utf8mb4",
    "mysql_collate": "utf8mb4_0900_as_ci",
}


def utcnow() -> datetime:
    """Naive UTC timestamp (the database stores datetimes without timezone)."""
    return datetime.now(UTC).replace(tzinfo=None)


class Deck(db.Model):
    __table_args__ = MYSQL_TABLE

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, unique=True)
    description = db.Column(db.Text, default="")
    cards = db.relationship(
        "Card", back_populates="deck", cascade="all, delete-orphan", lazy="dynamic"
    )

    def due_count(self, now: datetime | None = None) -> int:
        return self.cards.filter(Card.due <= (now or utcnow())).count()


class Card(db.Model):
    __table_args__ = MYSQL_TABLE

    id = db.Column(db.Integer, primary_key=True)
    deck_id = db.Column(db.Integer, db.ForeignKey("deck.id"), nullable=False, index=True)
    word = db.Column(db.String(200), nullable=False)
    meaning = db.Column(db.String(500), nullable=False)
    phonetic = db.Column(db.String(200), default="")
    example = db.Column(db.Text, default="")

    # Spaced-repetition state (see srs.py)
    ease = db.Column(db.Double, nullable=False, default=2.5)
    interval_days = db.Column(db.Integer, nullable=False, default=0)
    repetitions = db.Column(db.Integer, nullable=False, default=0)
    due = db.Column(UtcDateTime, nullable=False, default=utcnow, index=True)

    deck = db.relationship("Deck", back_populates="cards")


class AppMeta(db.Model):
    """Small facts about the database itself, e.g. that first-run setup is done."""

    __table_args__ = MYSQL_TABLE

    name = db.Column(db.String(50), primary_key=True)
    value = db.Column(db.String(200), nullable=False)
