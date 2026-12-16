import random

from english_study.quiz import build_quiz

CARDS = [(i, f"word{i}", f"meaning{i}") for i in range(10)]


def test_each_question_has_correct_answer_among_unique_options():
    questions = build_quiz(CARDS, num_questions=5, rng=random.Random(1))
    assert len(questions) == 5
    for q in questions:
        assert q.answer in q.options
        assert len(q.options) == 4
        assert len(set(q.options)) == 4


def test_small_deck_gets_fewer_options():
    questions = build_quiz(CARDS[:2], num_questions=10)
    assert len(questions) == 2
    assert all(len(q.options) == 2 for q in questions)
