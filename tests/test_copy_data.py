from datetime import datetime

import pytest
from sqlalchemy import create_engine, func, insert, select

from english_study.copy_data import copy_data
from english_study.models import Card, Deck, db

DUE = datetime(2026, 1, 2, 3, 4, 5, 678901)


@pytest.fixture
def source(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'source.db'}")
    db.metadata.create_all(engine)
    with engine.begin() as conn:
        conn.execute(insert(Deck.__table__).values(id=7, name="Tiếng Anh"))
        conn.execute(
            insert(Card.__table__).values(
                id=9, deck_id=7, word="apple", meaning="quả táo", ease=2.36, repetitions=3, due=DUE
            )
        )
    return engine


@pytest.fixture
def target(tmp_path):
    return create_engine(f"sqlite:///{tmp_path / 'target.db'}")


def test_copies_rows_with_ids_and_progress(source, target):
    assert copy_data(source, target) == {"deck": 1, "card": 1}
    with target.connect() as conn:
        card = conn.execute(select(Card.__table__)).one()
    assert (card.id, card.deck_id, card.meaning) == (9, 7, "quả táo")
    assert (card.ease, card.repetitions, card.due) == (2.36, 3, DUE)


def test_refuses_target_that_already_has_data(source, target):
    copy_data(source, target)
    with pytest.raises(ValueError):
        copy_data(source, target)
    with target.connect() as conn:
        assert conn.scalar(select(func.count()).select_from(Card.__table__)) == 1
