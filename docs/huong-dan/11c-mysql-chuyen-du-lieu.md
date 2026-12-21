# Phần 11c: Chuyển dữ liệu từ SQLite sang MySQL (Thành viên 3)

**Mục tiêu:** một lệnh chép toàn bộ bộ thẻ, thẻ và **tiến độ ôn** từ file SQLite sang MySQL. File cũ không bị thay đổi.

> **Nhánh:** `phan-11c-chuyen-du-lieu`. **File của bạn:** `copy_data.py`, `tests/test_copy_data.py` (đều là file mới).
> **Điều kiện:** đã xong bước 1–3 của [phần 11](11-mysql-phan-cong.md).

## Kiến thức trước khi làm

- **Engine**: đối tượng SQLAlchemy đại diện cho một database. Script này cần hai engine cùng lúc: **nguồn** (SQLite) và **đích** (MySQL).
- **Transaction**: nhóm nhiều lệnh thành một khối "được cả hoặc không gì cả". Lỗi giữa chừng thì database quay về như trước (**rollback**).
- **Khoá ngoại**: MySQL kiểm tra `card.deck_id` phải trỏ tới bộ có thật, nên phải chép `deck` **trước** `card`.

## Bước 1: Viết script: `src/english_study/copy_data.py`

> **Là gì?** Hàm `copy_data(source, target)` chép dữ liệu, và `main()` để chạy từ terminal.
>
> **Vì sao cần?** Hai database lưu dữ liệu theo cách khác nhau, không thể chép file sang. Tách hàm khỏi `main()` để test được mà không cần MySQL.

```python
"""Copy decks and cards from the SQLite file into the database at DATABASE_URL.

uv run --env-file .env python -m english_study.copy_data
"""

import os
import sys

from sqlalchemy import Engine, create_engine, func, insert, select

from .config import database_path
from .models import Card, Deck, db

TABLES = [Deck.__table__, Card.__table__]  # parents first: card.deck_id points to deck


def copy_data(source: Engine, target: Engine) -> dict[str, int]:
    """Copy every row, keeping ids. Returns the number of rows copied per table."""
    db.metadata.create_all(target)
    counts = {}
    # One transaction: if any row fails, the target stays empty.
    with source.connect() as src, target.begin() as dst:
        for table in TABLES:
            if dst.scalar(select(func.count()).select_from(table)):
                raise ValueError(f"Bảng {table.name} ở database đích đã có dữ liệu.")
        for table in TABLES:
            rows = [dict(row) for row in src.execute(select(table)).mappings()]
            if rows:
                dst.execute(insert(table), rows)
            counts[table.name] = len(rows)
    return counts


def main() -> None:
    url = os.environ.get("DATABASE_URL")
    if not url:
        sys.exit("Chưa đặt DATABASE_URL (database đích).")
    path = database_path()
    if not path.exists():
        sys.exit(f"Không tìm thấy file SQLite: {path}")
    try:
        counts = copy_data(create_engine(f"sqlite:///{path.as_posix()}"), create_engine(url))
    except ValueError as error:
        sys.exit(str(error))
    print(f"Đã chép {counts['deck']} bộ thẻ, {counts['card']} thẻ.")


if __name__ == "__main__":
    main()
```

- `db.metadata.create_all(target)`: tạo bảng nếu chưa có, dùng đúng định nghĩa trong `models.py`.
- `target.begin()`: mở transaction, tự commit khi xong và tự rollback khi có lỗi.
- Đích phải **trống**: nếu không, `id` sẽ trùng hoặc dữ liệu bị lẫn. Script dừng lại thay vì ghi đè.
- Giữ nguyên `id`, nên quan hệ thẻ ↔ bộ vẫn đúng.
- Kiểm tra `path.exists()` vì SQLite sẽ lặng lẽ **tạo file rỗng** nếu file không tồn tại.

## Bước 2: Viết test: `tests/test_copy_data.py`

> **Là gì?** Tạo hai database tạm, chép từ cái này sang cái kia rồi so sánh.
>
> **Vì sao cần?** Mất tiến độ ôn là lỗi nghiêm trọng nhất của việc chuyển đổi. Ở đây dùng SQLite cho cả hai đầu, để test chạy nhanh và không cần MySQL.

```python
from datetime import datetime

import pytest
from sqlalchemy import create_engine, func, insert, select

from english_study.copy_data import copy_data
from english_study.models import Card, Deck, db

DUE = datetime(2026, 1, 2, 3, 4, 5, 678901)


@pytest.fixture
def source(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'source.db'}")
    db.metadata.create_all(engine)
    with engine.begin() as conn:
        conn.execute(insert(Deck.__table__).values(id=7, name="Tiếng Anh"))
        conn.execute(
            insert(Card.__table__).values(
                id=9, deck_id=7, word="apple", meaning="quả táo", ease=2.36, repetitions=3, due=DUE
            )
        )
    return engine


@pytest.fixture
def target(tmp_path):
    return create_engine(f"sqlite:///{tmp_path / 'target.db'}")


def test_copies_rows_with_ids_and_progress(source, target):
    assert copy_data(source, target) == {"deck": 1, "card": 1}
    with target.connect() as conn:
        card = conn.execute(select(Card.__table__)).one()
    assert (card.id, card.deck_id, card.meaning) == (9, 7, "quả táo")
    assert (card.ease, card.repetitions, card.due) == (2.36, 3, DUE)


def test_refuses_target_that_already_has_data(source, target):
    copy_data(source, target)
    with pytest.raises(ValueError):
        copy_data(source, target)
    with target.connect() as conn:
        assert conn.scalar(select(func.count()).select_from(Card.__table__)) == 1
```

## ✅ Kiểm tra

```bash
uv run pytest
uv run ruff check .
```

Chép thử sang một file SQLite khác, không đụng tới MySQL:

```bash
# macOS
DATABASE_URL=sqlite:///thu.db uv run python -m english_study.copy_data
```

```powershell
# Windows PowerShell
$env:DATABASE_URL="sqlite:///thu.db"; uv run python -m english_study.copy_data; Remove-Item Env:DATABASE_URL
```

Thấy "Đã chép ... bộ thẻ, ... thẻ." Chạy lần hai phải báo "đã có dữ liệu". Xong thì xoá `thu.db`.

> **Đừng chép sang MySQL thật lúc này.** Nhánh của bạn chưa có model của phần 11b, nên bảng tạo ra sẽ sai kiểu cột. Việc đó làm ở phần 11e.

```bash
git add src tests && git commit -m "Phần 11c: chép dữ liệu SQLite sang MySQL"
git push -u origin phan-11c-chuyen-du-lieu
```

## Khi chép bị lỗi (dùng ở phần 11e)

Mọi lỗi đều rollback, đích vẫn trống. Sửa dữ liệu **trong app chạy SQLite**, rồi chép lại.

| Lỗi | Nguyên nhân | Cách sửa |
|---|---|---|
| `Duplicate entry ... for key 'deck.name'` | Hai tên chỉ khác hoa thường ở chữ có dấu ("Ăn", "ăn"). SQLite chỉ đổi hoa thường cho chữ không dấu nên đã cho qua | Đổi tên một bộ |
| `foreign key constraint fails` | Thẻ trỏ tới bộ đã xoá. SQLite mặc định không kiểm tra khoá ngoại | Xoá các thẻ mồ côi trong file SQLite |
| `Data too long for column` | Chuỗi dài hơn giới hạn cột. SQLite không bắt buộc giới hạn này | Rút ngắn nội dung |

## 🧠 Ghi nhớ

- Chép bảng cha trước, bảng con sau.
- Transaction giúp việc chép an toàn: không bao giờ có trạng thái chép dở.
- SQLite dễ dãi hơn MySQL, nên dữ liệu cũ có thể lộ lỗi khi chuyển sang.

## 💬 Câu hỏi tự kiểm tra

- Nếu chép `card` trước `deck` thì MySQL báo lỗi gì?
- Vì sao script từ chối chép vào database đã có dữ liệu?
- Vì sao không gọi `create_app()` trong script này? (Gợi ý: xem `seed_sample_deck_once`.)
