"""SM-2 spaced repetition, kept free of Flask/DB so it is easy to test."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import IntEnum

MIN_EASE = 1.3


class Grade(IntEnum):
    """The four answer buttons, mapped onto SM-2 quality (0-5)."""

    AGAIN = 1  # forgot
    HARD = 3
    GOOD = 4
    EASY = 5


@dataclass(frozen=True)
class SrsState:
    ease: float = 2.5
    interval_days: int = 0
    repetitions: int = 0


def review(state: SrsState, grade: Grade, now: datetime) -> tuple[SrsState, datetime]:
    """Return the new state and the next due time after answering with `grade`."""
    q = int(grade)

    if q < 3:
        # Forgot: start over, see it again in 10 minutes.
        new = SrsState(ease=max(MIN_EASE, state.ease - 0.2), interval_days=0, repetitions=0)
        return new, now + timedelta(minutes=10)

    ease = state.ease + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02))
    ease = max(MIN_EASE, ease)

    if state.repetitions == 0:
        interval = 1
    elif state.repetitions == 1:
        interval = 6
    else:
        interval = round(state.interval_days * ease)

    new = SrsState(ease=ease, interval_days=interval, repetitions=state.repetitions + 1)
    return new, now + timedelta(days=interval)


def humanize(delta: timedelta) -> str:
    """Short Vietnamese duration, e.g. '10 phút', '6 ngày'."""
    minutes = max(1, round(delta.total_seconds() / 60))
    if minutes < 60:
        return f"{minutes} phút"
    hours = round(minutes / 60)
    if hours < 24:
        return f"{hours} giờ"
    days = round(hours / 24)
    if days < 30:
        return f"{days} ngày"
    if days < 365:
        return f"{round(days / 30)} tháng"
    return f"{round(days / 365)} năm"
