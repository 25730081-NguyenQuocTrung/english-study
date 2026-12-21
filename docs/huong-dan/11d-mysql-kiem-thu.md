# Phần 11d: Kiểm thử trên cả SQLite và MySQL (Thành viên 4)

**Mục tiêu:** cùng một bộ test chạy được trên hai database, và có test cho đúng những chỗ hai database khác nhau.

> **Nhánh:** `phan-11d-kiem-thu`. **File của bạn:** `tests/conftest.py`, `tests/test_database.py`.
> **Điều kiện:** đã xong bước 1–3 của [phần 11](11-mysql-phan-cong.md).

## Kiến thức trước khi làm

Test hiện tại dùng SQLite trong RAM: nhanh, không cần cài gì. Nhưng test xanh trên SQLite **không chứng minh** app đúng trên MySQL. Vì vậy:

- `uv run pytest`: SQLite, chạy liên tục khi đang code.
- `uv run --env-file .env pytest`: MySQL, chạy trước khi gộp.

## Bước 1: Cho fixture chọn database: `tests/conftest.py`

> **Là gì?** Fixture `app` đọc `TEST_DATABASE_URL`; không có thì dùng SQLite trong RAM.
>
> **Vì sao cần?** Mọi test đều đi qua fixture này, nên chỉ sửa một chỗ là cả bộ test chạy được trên MySQL.

```python
import os

import pytest
from sqlalchemy import make_url

from english_study import create_app
from english_study.models import Deck, db
from english_study.seed import import_csv

CSV = """word,meaning,phonetic,example
apple,quả táo,,I eat an apple.
book,quyển sách,,
cat,con mèo,,
dog,con chó,,
egg,quả trứng,,
"""


def _test_database_uri() -> str:
    """In-memory SQLite, or the MySQL database in TEST_DATABASE_URL."""
    uri = os.environ.get("TEST_DATABASE_URL")
    if not uri:
        return "sqlite:///:memory:"
    # Tests drop every table, so never let them near a real database.
    if not (make_url(uri).database or "").endswith("_test"):
        pytest.exit("TEST_DATABASE_URL phải trỏ tới database có tên kết thúc bằng _test")
    return uri


@pytest.fixture
def app():
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": _test_database_uri()})
    with app.app_context():
        db.drop_all()  # leftovers of an interrupted run
        db.create_all()
        deck = Deck(name="Test")
        db.session.add(deck)
        import_csv(deck, CSV)
        db.session.commit()
        yield app
        db.session.remove()  # release locks, or MySQL blocks DROP TABLE
        db.drop_all()
        db.engine.dispose()


@pytest.fixture
def client(app):
    return app.test_client()
```

- **Chốt an toàn:** test xoá mọi bảng, nên tên database phải kết thúc bằng `_test`. Trỏ nhầm sang database thật thì pytest dừng ngay.
- `drop_all()` rồi `create_all()` ở đầu: dọn phần còn sót nếu lần chạy trước bị ngắt giữa chừng. SQLite trong RAM tự mất khi xong, còn MySQL thì không.
- `db.session.remove()` trước `drop_all()`: session còn mở sẽ giữ khoá, làm `DROP TABLE` bị treo.
- `db.engine.dispose()`: đóng kết nối sau mỗi test, tránh dồn quá nhiều kết nối tới MySQL.

## Bước 2: Test các điểm khác nhau: `tests/test_database.py`

> **Là gì?** 5 test cho dấu tiếng Việt, ký tự phiên âm, micro giây, số thực và ràng buộc trùng tên.
>
> **Vì sao cần?** Đây là những lỗi chỉ xuất hiện khi đổi database. Test cũ không nhắm vào chúng.

```python
"""Behaviour that must be the same on SQLite and MySQL."""

from datetime import datetime

import pytest
from sqlalchemy.exc import IntegrityError

from english_study.models import Card, Deck, db


def _deck():
    return db.session.query(Deck).filter_by(name="Test").one()


def test_names_differing_only_in_accents_are_different(client):
    for name in ("Má", "Mã", "Mà"):
        assert client.post("/decks/new", data={"name": name}).status_code == 302
    assert db.session.query(Deck).count() == 4


def test_vietnamese_and_ipa_text_round_trips(app):
    card = Card(deck=_deck(), word="ability", meaning="khả năng 👍", phonetic="/əˈbɪl.ə.ti/")
    db.session.add(card)
    db.session.commit()
    db.session.refresh(card)
    assert (card.meaning, card.phonetic) == ("khả năng 👍", "/əˈbɪl.ə.ti/")


def test_due_keeps_microseconds(app):
    card = _deck().cards.first()
    card.due = datetime(2026, 1, 2, 3, 4, 5, 678901)
    db.session.commit()
    db.session.refresh(card)
    assert card.due == datetime(2026, 1, 2, 3, 4, 5, 678901)


def test_ease_keeps_double_precision(app):
    card = _deck().cards.first()
    card.ease = 2.3600000000000003
    db.session.commit()
    db.session.refresh(card)
    assert card.ease == 2.3600000000000003


def test_duplicate_deck_name_is_rejected_by_the_database(app):
    db.session.add(Deck(name="Test"))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()
```

| Test | Bắt lỗi gì |
|---|---|
| `..._only_in_accents_...` | Collation không phân biệt dấu |
| `..._text_round_trips` | Bảng mã không lưu được emoji, ký tự IPA |
| `..._microseconds` | `DATETIME` làm tròn đến giây |
| `..._double_precision` | `FLOAT` chỉ có 4 byte |
| `..._rejected_by_the_database` | Mất ràng buộc `UNIQUE` |

## ✅ Kiểm tra

```bash
uv run pytest            # SQLite: tất cả xanh
uv run ruff check .
```

Thử chốt an toàn: sửa tạm `TEST_DATABASE_URL` trong `.env` thành database `english_study`, chạy `uv run --env-file .env pytest`. Pytest phải dừng với thông báo "phải trỏ tới database có tên kết thúc bằng _test". **Nhớ sửa lại.**

Chạy trên MySQL:

```bash
uv run --env-file .env pytest
```

> **Trên nhánh của bạn sẽ có test đỏ, và đó là điều tốt.** Khoảng 4–5 test: micro giây, số thực, `test_sample_deck_is_seeded_only_once` (còn dùng `PRAGMA`), `test_edit_card_keeps_review_progress` và `test_reset_card` (so sánh `due`; test này lúc đỏ lúc xanh tuỳ giây được làm tròn lên hay xuống). Chúng chứng minh bộ test bắt được lỗi. Sau khi gộp phần 11b, tất cả phải xanh.
> Nếu **mọi** test đều lỗi thì là lỗi kết nối: xem bảng "Lỗi thường gặp" ở phần 11.

```bash
git add tests && git commit -m "Phần 11d: chạy test trên SQLite và MySQL"
git push -u origin phan-11d-kiem-thu
```

## 🧠 Ghi nhớ

- Test nên chạy trên đúng loại database mà app sẽ dùng.
- Test có xoá dữ liệu thì phải có chốt chặn để không chạm vào dữ liệu thật.
- Test đỏ trước, xanh sau khi sửa: bằng chứng rằng test có tác dụng.

## 💬 Câu hỏi tự kiểm tra

- Vì sao vẫn giữ SQLite làm mặc định khi chạy test?
- Điều gì xảy ra nếu bỏ `db.session.remove()`?
- Kể một lỗi mà test trên SQLite không bao giờ phát hiện được.
