"""Multiple-choice quiz generation, independent of Flask/DB."""

import random
from dataclasses import dataclass


@dataclass(frozen=True)
class Question:
    card_id: int
    word: str
    options: list[str]  # meanings, one of them correct
    answer: str


def build_quiz(
    cards: list[tuple[int, str, str]],
    num_questions: int = 10,
    num_options: int = 4,
    rng: random.Random | None = None,
) -> list[Question]:
    """cards: (card_id, word, meaning). Distractors are meanings of other cards."""
    rng = rng or random.Random()
    meanings = list({meaning for _, _, meaning in cards})
    picked = rng.sample(cards, k=min(num_questions, len(cards)))

    questions = []
    for card_id, word, meaning in picked:
        others = [m for m in meanings if m != meaning]
        distractors = rng.sample(others, k=min(num_options - 1, len(others)))
        options = [meaning, *distractors]
        rng.shuffle(options)
        questions.append(Question(card_id=card_id, word=word, options=options, answer=meaning))
    return questions
