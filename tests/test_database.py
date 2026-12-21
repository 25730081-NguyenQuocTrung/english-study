"""Behaviour that must be the same on SQLite and MySQL."""

from datetime import datetime

import pytest
from sqlalchemy.exc import IntegrityError

from english_study.models import Card, Deck, db


def _deck():
    return db.session.query(Deck).filter_by(name="Test").one()


def test_names_differing_only_in_accents_are_different(client):
    for name in ("Má", "Mã", "Mà"):
        assert client.post("/decks/new", data={"name": name}).status_code == 302
    assert db.session.query(Deck).count() == 4


def test_vietnamese_and_ipa_text_round_trips(app):
    card = Card(deck=_deck(), word="ability", meaning="khả năng 👍", phonetic="/əˈbɪl.ə.ti/")
    db.session.add(card)
    db.session.commit()
    db.session.refresh(card)
    assert (card.meaning, card.phonetic) == ("khả năng 👍", "/əˈbɪl.ə.ti/")


def test_due_keeps_microseconds(app):
    card = _deck().cards.first()
    card.due = datetime(2026, 1, 2, 3, 4, 5, 678901)
    db.session.commit()
    db.session.refresh(card)
    assert card.due == datetime(2026, 1, 2, 3, 4, 5, 678901)


def test_ease_keeps_double_precision(app):
    card = _deck().cards.first()
    card.ease = 2.3600000000000003
    db.session.commit()
    db.session.refresh(card)
    assert card.ease == 2.3600000000000003


def test_duplicate_deck_name_is_rejected_by_the_database(app):
    db.session.add(Deck(name="Test"))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()
