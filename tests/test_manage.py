from datetime import timedelta

from english_study.models import Card, Deck, db, utcnow
from english_study.seed import SAMPLE_DECK_NAME, seed_sample_deck_once


def _deck():
    return db.session.query(Deck).filter_by(name="Test").one()


# ---------- Decks ----------


def test_create_deck_redirects_to_its_page(client):
    resp = client.post("/decks/new", data={"name": "  IELTS   Writing ", "description": "x"})
    assert resp.status_code == 302
    deck = db.session.query(Deck).filter_by(name="IELTS Writing").one()
    assert resp.headers["Location"].endswith(f"/decks/{deck.id}")


def test_create_deck_requires_name(client):
    resp = client.post("/decks/new", data={"name": "  "})
    assert "Nhập tên bộ thẻ." in resp.get_data(as_text=True)
    assert db.session.query(Deck).count() == 1


def test_deck_name_must_be_unique_ignoring_case(client):
    resp = client.post("/decks/new", data={"name": "test"})
    assert "Đã có bộ thẻ trùng tên" in resp.get_data(as_text=True)


def test_rename_deck_to_its_own_name_is_allowed(client):
    deck = _deck()
    resp = client.post(f"/decks/{deck.id}/edit", data={"name": "TEST", "description": "d"})
    assert resp.status_code == 302
    assert deck.name == "TEST"


def test_delete_deck_removes_its_cards(client):
    deck = _deck()
    assert client.get(f"/decks/{deck.id}/delete").status_code == 200  # confirmation page
    resp = client.post(f"/decks/{deck.id}/delete")
    assert resp.status_code == 302
    assert db.session.query(Deck).count() == 0
    assert db.session.query(Card).count() == 0


# ---------- Cards ----------


def test_add_card(client):
    deck = _deck()
    resp = client.post(
        f"/decks/{deck.id}/cards",
        data={"word": " fish ", "meaning": "con cá", "phonetic": "", "example": ""},
    )
    assert resp.status_code == 302
    card = deck.cards.filter_by(word="fish").one()
    assert card.meaning == "con cá"
    assert card.due <= utcnow()  # new cards are due immediately


def test_add_card_rejects_duplicate_word_ignoring_case(client):
    deck = _deck()
    before = deck.cards.count()
    resp = client.post(f"/decks/{deck.id}/cards", data={"word": "Apple", "meaning": "táo"})
    assert resp.status_code == 422
    assert "đã có trong bộ thẻ này" in resp.get_data(as_text=True)
    assert deck.cards.count() == before


def test_add_card_keeps_typed_values_on_error(client):
    deck = _deck()
    resp = client.post(f"/decks/{deck.id}/cards", data={"word": "fish", "meaning": ""})
    html = resp.get_data(as_text=True)
    assert resp.status_code == 422
    assert "Nhập nghĩa của từ." in html
    assert 'value="fish"' in html


def test_same_word_allowed_in_another_deck(client):
    other = Deck(name="Other")
    db.session.add(other)
    db.session.commit()
    resp = client.post(f"/decks/{other.id}/cards", data={"word": "apple", "meaning": "táo"})
    assert resp.status_code == 302


def test_edit_card_keeps_review_progress(client):
    card = _deck().cards.filter_by(word="apple").one()
    due = utcnow() + timedelta(days=6)
    card.repetitions, card.interval_days, card.due = 2, 6, due
    db.session.commit()

    resp = client.post(
        f"/cards/{card.id}/edit",
        data={"word": "apple", "meaning": "quả táo tây", "phonetic": "", "example": ""},
    )
    assert resp.status_code == 302
    db.session.refresh(card)
    assert card.meaning == "quả táo tây"
    assert (card.repetitions, card.interval_days, card.due) == (2, 6, due)


def test_edit_card_may_keep_its_own_word(client):
    card = _deck().cards.filter_by(word="apple").one()
    resp = client.post(f"/cards/{card.id}/edit", data={"word": "Apple", "meaning": "táo"})
    assert resp.status_code == 302


def test_edit_card_rejects_word_of_another_card(client):
    card = _deck().cards.filter_by(word="apple").one()
    resp = client.post(f"/cards/{card.id}/edit", data={"word": "book", "meaning": "táo"})
    assert "đã có trong bộ thẻ này" in resp.get_data(as_text=True)


def test_reset_card(client):
    card = _deck().cards.filter_by(word="apple").one()
    card.repetitions, card.interval_days, card.ease = 3, 15, 2.8
    card.due = utcnow() + timedelta(days=15)
    db.session.commit()

    client.post(f"/cards/{card.id}/reset")
    db.session.refresh(card)
    assert (card.repetitions, card.interval_days, card.ease) == (0, 0, 2.5)
    assert card.due <= utcnow()


def test_delete_card(client):
    card = _deck().cards.filter_by(word="apple").one()
    resp = client.post(f"/cards/{card.id}/delete")
    assert resp.status_code == 302
    assert db.session.get(Card, card.id) is None


# ---------- Pages render ----------


def test_management_pages_render(client):
    deck = _deck()
    card = deck.cards.first()
    for url in [
        "/decks/new",
        f"/decks/{deck.id}",
        f"/decks/{deck.id}/edit",
        f"/cards/{card.id}/edit",
    ]:
        assert client.get(url).status_code == 200, url


def test_empty_deck_pages(client):
    client.post("/decks/new", data={"name": "Empty"})
    deck = db.session.query(Deck).filter_by(name="Empty").one()
    assert "Bộ thẻ còn trống" in client.get(f"/decks/{deck.id}/study").get_data(as_text=True)
    assert "Chưa có thẻ" in client.get("/").get_data(as_text=True)


# ---------- Sample deck ----------


def test_sample_deck_is_seeded_only_once(app):
    db.session.query(Card).delete()
    db.session.query(Deck).delete()
    db.session.commit()

    seed_sample_deck_once()
    assert db.session.query(Deck).filter_by(name=SAMPLE_DECK_NAME).count() == 1

    db.session.query(Card).delete()
    db.session.query(Deck).delete()
    db.session.commit()
    seed_sample_deck_once()  # user deleted everything: do not bring it back
    assert db.session.query(Deck).count() == 0
