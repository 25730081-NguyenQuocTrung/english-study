from datetime import datetime, timedelta

from english_study.srs import MIN_EASE, Grade, SrsState, review

NOW = datetime(2026, 1, 1, 12, 0)


def test_first_good_answer_schedules_one_day():
    state, due = review(SrsState(), Grade.GOOD, NOW)
    assert state.repetitions == 1
    assert due == NOW + timedelta(days=1)


def test_second_good_answer_schedules_six_days():
    state, _ = review(SrsState(), Grade.GOOD, NOW)
    state, due = review(state, Grade.GOOD, NOW)
    assert due == NOW + timedelta(days=6)


def test_intervals_grow_after_that():
    state = SrsState()
    for _ in range(3):
        state, due = review(state, Grade.GOOD, NOW)
    assert state.interval_days > 6


def test_again_resets_and_shows_soon():
    state = SrsState(ease=2.5, interval_days=15, repetitions=4)
    state, due = review(state, Grade.AGAIN, NOW)
    assert state.repetitions == 0
    assert due == NOW + timedelta(minutes=10)
    assert state.ease < 2.5


def test_ease_never_below_minimum():
    state = SrsState(ease=MIN_EASE)
    state, _ = review(state, Grade.AGAIN, NOW)
    assert state.ease == MIN_EASE


def test_humanize():
    from english_study.srs import humanize

    assert humanize(timedelta(minutes=10)) == "10 phút"
    assert humanize(timedelta(hours=3)) == "3 giờ"
    assert humanize(timedelta(days=6)) == "6 ngày"
    assert humanize(timedelta(days=90)) == "3 tháng"
