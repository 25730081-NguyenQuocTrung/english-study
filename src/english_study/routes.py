from flask import Blueprint, abort, redirect, render_template, request, url_for

from . import srs
from .models import Card, Deck, db, utcnow
from .quiz import build_quiz

bp = Blueprint("main", __name__)

GRADE_LABELS = [
    (srs.Grade.AGAIN, "Quên", "again"),
    (srs.Grade.HARD, "Khó", "hard"),
    (srs.Grade.GOOD, "Nhớ", "good"),
    (srs.Grade.EASY, "Dễ", "easy"),
]


@bp.app_template_filter("humanize")
def humanize_filter(delta):
    return srs.humanize(delta)


@bp.get("/")
def index():
    now = utcnow()
    decks = [
        {
            "deck": d,
            "total": d.cards.count(),
            "due": d.due_count(now),
            "learned": d.cards.filter(Card.repetitions > 0).count(),
        }
        for d in Deck.query.order_by(Deck.name).all()
    ]
    total_due = sum(d["due"] for d in decks)
    first_due = next((d["deck"] for d in decks if d["due"]), None)
    return render_template("index.html", decks=decks, total_due=total_due, first_due=first_due)


# ---------- Flashcards ----------


@bp.get("/decks/<int:deck_id>/study")
def study(deck_id: int):
    deck = db.get_or_404(Deck, deck_id)
    now = utcnow()
    card = deck.cards.filter(Card.due <= now).order_by(Card.due).first()

    choices, next_due_in = [], None
    if card:
        state = srs.SrsState(card.ease, card.interval_days, card.repetitions)
        for grade, label, css in GRADE_LABELS:
            _, due = srs.review(state, grade, now)
            choices.append({"grade": grade, "label": label, "css": css, "after": due - now})
    else:
        upcoming = deck.cards.order_by(Card.due).first()
        if upcoming:
            next_due_in = upcoming.due - now

    return render_template(
        "study.html",
        deck=deck,
        card=card,
        remaining=deck.due_count(now),
        choices=choices,
        next_due_in=next_due_in,
    )


@bp.post("/cards/<int:card_id>/review")
def review(card_id: int):
    card = db.get_or_404(Card, card_id)
    try:
        grade = srs.Grade(int(request.form["grade"]))
    except (KeyError, ValueError):
        abort(400)

    state = srs.SrsState(card.ease, card.interval_days, card.repetitions)
    new, due = srs.review(state, grade, utcnow())
    card.ease, card.interval_days, card.repetitions, card.due = (
        new.ease,
        new.interval_days,
        new.repetitions,
        due,
    )
    db.session.commit()
    return redirect(url_for("main.study", deck_id=card.deck_id))


# ---------- Quiz ----------


@bp.get("/decks/<int:deck_id>/quiz")
def quiz(deck_id: int):
    deck = db.get_or_404(Deck, deck_id)
    cards = [(c.id, c.word, c.meaning) for c in deck.cards]
    questions = build_quiz(cards, num_questions=10)
    return render_template("quiz.html", deck=deck, questions=questions)


@bp.post("/decks/<int:deck_id>/quiz")
def grade_quiz(deck_id: int):
    deck = db.get_or_404(Deck, deck_id)
    card_ids = [int(i) for i in request.form.getlist("card_id")]
    cards = {c.id: c for c in deck.cards.filter(Card.id.in_(card_ids))}

    results = []
    for cid in card_ids:
        card = cards.get(cid)
        if card is None:
            continue
        chosen = request.form.get(f"answer_{cid}", "")
        results.append((card, chosen, chosen == card.meaning))

    score = sum(ok for _, _, ok in results)
    return render_template("quiz_result.html", deck=deck, results=results, score=score)
