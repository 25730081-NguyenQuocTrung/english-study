from english_study.models import Card, Deck, db, utcnow


def test_index_lists_deck(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert "Test" in resp.get_data(as_text=True)


def test_review_pushes_card_into_the_future(app, client):
    card = db.session.query(Card).first()
    resp = client.post(f"/cards/{card.id}/review", data={"grade": 4})
    assert resp.status_code == 302
    db.session.refresh(card)
    assert card.due > utcnow()
    assert card.repetitions == 1


def test_review_rejects_bad_grade(client):
    card = db.session.query(Card).first()
    assert client.post(f"/cards/{card.id}/review", data={"grade": 99}).status_code == 400


def test_quiz_grading(client):
    deck = db.session.query(Deck).first()
    cards = deck.cards.all()
    right, wrong = cards[0], cards[1]
    resp = client.post(
        f"/decks/{deck.id}/quiz",
        data={
            "card_id": [right.id, wrong.id],
            f"answer_{right.id}": right.meaning,
            f"answer_{wrong.id}": "sai",
        },
    )
    assert resp.status_code == 200
    assert "Điểm: 1 trên 2" in resp.get_data(as_text=True)
