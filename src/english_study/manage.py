"""Creating, editing and deleting decks and cards."""

from flask import Blueprint, flash, redirect, render_template, request, url_for
from sqlalchemy import func

from .models import Card, Deck, db, utcnow

bp = Blueprint("manage", __name__)

DECK_NAME_MAX = 120
CARD_LIMITS = {"word": 200, "meaning": 500, "phonetic": 200, "example": 1000}


# ---------- Validation ----------


def _clean(form, field: str) -> str:
    return " ".join((form.get(field) or "").split())  # trim + collapse whitespace


def validate_deck(form, deck: Deck | None = None) -> tuple[dict, dict]:
    data = {"name": _clean(form, "name"), "description": (form.get("description") or "").strip()}
    errors = {}
    if not data["name"]:
        errors["name"] = "Nhập tên bộ thẻ."
    elif len(data["name"]) > DECK_NAME_MAX:
        errors["name"] = f"Tên bộ thẻ tối đa {DECK_NAME_MAX} ký tự."
    else:
        q = Deck.query.filter(func.lower(Deck.name) == data["name"].lower())
        if deck is not None:
            q = q.filter(Deck.id != deck.id)
        if q.first():
            errors["name"] = "Đã có bộ thẻ trùng tên. Chọn tên khác."
    return data, errors


def validate_card(form, deck: Deck, card: Card | None = None) -> tuple[dict, dict]:
    data = {f: _clean(form, f) for f in ("word", "meaning", "phonetic")}
    data["example"] = (form.get("example") or "").strip()
    errors = {}
    if not data["word"]:
        errors["word"] = "Nhập từ tiếng Anh."
    if not data["meaning"]:
        errors["meaning"] = "Nhập nghĩa của từ."
    for field, limit in CARD_LIMITS.items():
        if field not in errors and len(data[field]) > limit:
            errors[field] = f"Tối đa {limit} ký tự."
    if "word" not in errors:
        q = deck.cards.filter(func.lower(Card.word) == data["word"].lower())
        if card is not None:
            q = q.filter(Card.id != card.id)
        if q.first():
            errors["word"] = f"“{data['word']}” đã có trong bộ thẻ này."
    return data, errors


# ---------- Decks ----------


@bp.route("/decks/new", methods=["GET", "POST"])
def new_deck():
    data, errors = {}, {}
    if request.method == "POST":
        data, errors = validate_deck(request.form)
        if not errors:
            deck = Deck(**data)
            db.session.add(deck)
            db.session.commit()
            flash(f"Đã tạo bộ thẻ “{deck.name}”. Thêm thẻ đầu tiên bên dưới.")
            return redirect(url_for("manage.deck", deck_id=deck.id))
    return render_template("deck_form.html", deck=None, data=data, errors=errors)


@bp.get("/decks/<int:deck_id>")
def deck(deck_id: int):
    deck = db.get_or_404(Deck, deck_id)
    return _render_deck(deck, data={}, errors={})


def _render_deck(deck: Deck, data: dict, errors: dict, status: int = 200):
    cards = deck.cards.order_by(Card.id.desc()).all()  # newest first: see what you just added
    return (
        render_template(
            "deck.html", deck=deck, cards=cards, now=utcnow(), data=data, errors=errors
        ),
        status,
    )


@bp.route("/decks/<int:deck_id>/edit", methods=["GET", "POST"])
def edit_deck(deck_id: int):
    deck = db.get_or_404(Deck, deck_id)
    data = {"name": deck.name, "description": deck.description or ""}
    errors = {}
    if request.method == "POST":
        data, errors = validate_deck(request.form, deck)
        if not errors:
            deck.name, deck.description = data["name"], data["description"]
            db.session.commit()
            flash("Đã lưu thay đổi bộ thẻ.")
            return redirect(url_for("manage.deck", deck_id=deck.id))
    return render_template("deck_form.html", deck=deck, data=data, errors=errors)


@bp.route("/decks/<int:deck_id>/delete", methods=["GET", "POST"])
def delete_deck(deck_id: int):
    deck = db.get_or_404(Deck, deck_id)
    if request.method == "POST":
        name = deck.name
        Card.query.filter_by(deck_id=deck.id).delete()
        db.session.delete(deck)
        db.session.commit()
        flash(f"Đã xoá bộ thẻ “{name}”.")
        return redirect(url_for("main.index"))
    return render_template("deck_delete.html", deck=deck, card_count=deck.cards.count())


# ---------- Cards ----------


@bp.post("/decks/<int:deck_id>/cards")
def add_card(deck_id: int):
    deck = db.get_or_404(Deck, deck_id)
    data, errors = validate_card(request.form, deck)
    if errors:
        return _render_deck(deck, data=data, errors=errors, status=422)
    db.session.add(Card(deck=deck, **data))
    db.session.commit()
    flash(f"Đã thêm “{data['word']}”.")
    return redirect(url_for("manage.deck", deck_id=deck.id) + "#add-card")


@bp.route("/cards/<int:card_id>/edit", methods=["GET", "POST"])
def edit_card(card_id: int):
    card = db.get_or_404(Card, card_id)
    data = {f: getattr(card, f) or "" for f in CARD_LIMITS}
    errors = {}
    if request.method == "POST":
        data, errors = validate_card(request.form, card.deck, card)
        if not errors:
            for field, value in data.items():  # content only: review progress is kept
                setattr(card, field, value)
            db.session.commit()
            flash(f"Đã lưu thẻ “{card.word}”.")
            return redirect(url_for("manage.deck", deck_id=card.deck_id))
    return render_template("card_form.html", card=card, data=data, errors=errors, now=utcnow())


@bp.post("/cards/<int:card_id>/reset")
def reset_card(card_id: int):
    card = db.get_or_404(Card, card_id)
    card.ease, card.interval_days, card.repetitions, card.due = 2.5, 0, 0, utcnow()
    db.session.commit()
    flash(f"“{card.word}” sẽ được học lại từ đầu và đến hạn ôn ngay.")
    return redirect(url_for("manage.edit_card", card_id=card.id))


@bp.post("/cards/<int:card_id>/delete")
def delete_card(card_id: int):
    card = db.get_or_404(Card, card_id)
    deck_id, word = card.deck_id, card.word
    db.session.delete(card)
    db.session.commit()
    flash(f"Đã xoá thẻ “{word}”.")
    return redirect(url_for("manage.deck", deck_id=deck_id))
