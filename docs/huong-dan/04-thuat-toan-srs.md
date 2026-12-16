# Phần 04: Thuật toán lặp lại ngắt quãng SM-2

**Mục tiêu:** viết "bộ não" của app: quyết định **khi nào** cần ôn lại một thẻ. Đây là phần nên trình bày kỹ nhất khi thuyết trình.

## Kiến thức trước khi làm

### Lặp lại ngắt quãng (Spaced Repetition) là gì?

Theo **đường cong quên** (Ebbinghaus), trí nhớ phai dần theo thời gian. Ôn lại **đúng lúc sắp quên** giúp nhớ lâu hơn,
và mỗi lần nhớ được, khoảng cách tới lần ôn sau được **kéo dài** ra. Từ dễ thì ít phải ôn, từ khó thì ôn nhiều.

### SM-2 (SuperMemo 2, Piotr Woźniak, 1987)

Mỗi thẻ có 3 giá trị trạng thái:

| Biến | Ý nghĩa | Ban đầu |
|------|---------|---------|
| `ease` (EF) | Độ dễ, hệ số nhân khoảng cách. Càng cao càng giãn nhanh. Tối thiểu 1.3. | 2.5 |
| `interval_days` | Khoảng cách (ngày) lần gần nhất | 0 |
| `repetitions` | Số lần nhớ **liên tiếp** | 0 |

Sau mỗi lần ôn, người dùng tự chấm chất lượng `q` từ 0 đến 5. App có 4 nút: Quên = 1, Khó = 3, Nhớ = 4, Dễ = 5.

**Quy tắc:**

1. Nếu `q < 3` (quên): `repetitions = 0`, `interval = 0`, giảm `ease` 0.2, ôn lại sau **10 phút**.
2. Nếu `q >= 3` (nhớ):
   - `ease = ease + (0.1 − (5 − q) × (0.08 + (5 − q) × 0.02))`, không nhỏ hơn 1.3
     → Dễ (q=5): +0.10, Nhớ (q=4): ±0.00, Khó (q=3): −0.14
   - Khoảng cách: lần 1 → **1 ngày**, lần 2 → **6 ngày**, từ lần 3 → `interval cũ × ease` (làm tròn).
   - `repetitions += 1`.

**Ví dụ** luôn bấm "Nhớ": 1 ngày → 6 ngày → 15 ngày → 38 ngày → 95 ngày... Chỉ ~5 lần ôn đã nhớ được 3 tháng.

> Bản gốc SM-2 khi quên thì giữ nguyên `ease`. App này giảm `ease` 0.2 (giống Anki) để thẻ hay quên được ôn dày hơn.
> Đây là điểm "tuỳ biến" có thể nhắc khi thuyết trình.

## Bước 1: Viết `src/english_study/srs.py`

> **Là gì?** Module cài đặt thuật toán SM-2: nhận trạng thái thẻ + mức nhớ, trả về trạng thái mới + thời điểm ôn tiếp theo.
>
> **Vì sao cần?** Đây là "bộ não" quyết định khi nào ôn lại từng thẻ, giá trị cốt lõi của app. Viết riêng, không dính Flask/DB, để dễ hiểu, dễ test và có thể thay bằng thuật toán khác mà không đụng phần còn lại.

```python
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
```

Kỹ thuật Python đáng chú ý:

- **`IntEnum`**: các nút có tên rõ ràng (`Grade.GOOD`) nhưng vẫn là số (`int(Grade.GOOD) == 4`). `Grade(99)` báo `ValueError` → dùng để từ chối dữ liệu sai (phần 07).
- **`@dataclass(frozen=True)`**: class chỉ chứa dữ liệu, tự sinh `__init__`, `__eq__`; `frozen` = **bất biến**, không sửa được, buộc hàm trả về trạng thái **mới**.
- **Hàm thuần** (pure function): `review()` không đọc DB, không đọc đồng hồ. Thời gian `now` được **truyền vào** → test cho kết quả cố định.
- `humanize()` hiển thị "ôn lại sau 6 ngày" trên nút.

## Bước 2: Viết test: `tests/test_srs.py`

> **Là gì?** Các hàm kiểm tra tự động: gọi thuật toán với đầu vào biết trước, so với kết quả mong đợi.
>
> **Vì sao cần?** Thuật toán sai thì người học ôn sai lịch mà khó phát hiện bằng mắt. Test chạy trong tích tắc, chứng minh code đúng như công thức, và báo ngay nếu sau này ai đó sửa làm hỏng.

Đây là lần đầu viết test. Test thuần Python nên chưa cần Flask.

```python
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
```

## ✅ Kiểm tra

```bash
uv run pytest -v
```

6 test đều `PASSED`. Thử sửa `interval = 6` thành `interval = 5` → test thứ 2 báo FAILED. Đó là giá trị của test: bắt lỗi ngay khi logic bị đổi. Sửa lại rồi commit.

Thử tay trong Python để "cảm" thuật toán:

```bash
uv run python -c "
from datetime import datetime
from english_study.srs import *
s, now = SrsState(), datetime(2026,1,1)
for g in [Grade.GOOD]*5:
    s, due = review(s, g, now); print(s, due.date())
"
```

```bash
git add . && git commit -m "Phần 04: thuật toán SM-2 + test"
```

## 🧠 Ghi nhớ

- Tách thuật toán thành module thuần → dễ test, dễ thay thuật toán khác (FSRS...) mà không đụng Flask.
- Mỗi test có cấu trúc **Arrange – Act – Assert**: chuẩn bị dữ liệu, gọi hàm, kiểm tra kết quả.

## 💬 Câu hỏi tự kiểm tra

- Tính tay: thẻ mới bấm "Dễ" 3 lần liên tiếp thì `ease` và `interval` lần lượt là bao nhiêu?
- Vì sao `review()` nhận `now` làm tham số thay vì tự gọi `datetime.now()`?
- Vì sao dùng `frozen=True`?
