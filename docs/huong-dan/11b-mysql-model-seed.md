# Phần 11b: Model và dữ liệu mẫu cho MySQL (Thành viên 2)

**Mục tiêu:** các bảng hoạt động giống nhau trên SQLite và MySQL, và bỏ câu lệnh chỉ SQLite mới hiểu.

> **Nhánh:** `phan-11b-model-seed`. **File của bạn:** `models.py`, `seed.py`.
> **Điều kiện:** đã xong bước 1–3 của [phần 11](11-mysql-phan-cong.md).

## Kiến thức trước khi làm

ORM sinh SQL giúp ta, nhưng **không xoá hết khác biệt** giữa hai database. Có 4 chỗ dự án này bị ảnh hưởng:

| Chỗ | SQLite | MySQL | Hậu quả nếu bỏ qua |
|---|---|---|---|
| `PRAGMA user_version` | Có | Không có | App lỗi ngay khi khởi động |
| `DateTime` | Giữ micro giây | `DATETIME` làm tròn đến giây | Thẻ mới có thể "chưa đến hạn" trong chốc lát |
| `Float` | Số thực 8 byte | `FLOAT` chỉ 4 byte | Hệ số `ease` bị làm tròn |
| So sánh chuỗi | Phân biệt dấu | Mặc định **không** phân biệt dấu | "Má" và "Mã" bị báo trùng tên |

**Collation** là bộ quy tắc so sánh và sắp xếp chữ. Tên `utf8mb4_0900_as_ci` đọc là: bảng mã `utf8mb4`, quy tắc Unicode 9.0, **a**ccent **s**ensitive (phân biệt dấu), **c**ase **i**nsensitive (không phân biệt hoa thường).

## Bước 1: Sửa `src/english_study/models.py`

> **Là gì?** Đổi 2 kiểu cột, gắn tuỳ chọn MySQL cho mỗi bảng, thêm bảng `app_meta`.
>
> **Vì sao cần?** Model là nơi duy nhất định nghĩa cấu trúc bảng. Sửa ở đây thì route, quiz và SRS không phải đổi gì.

```python
from datetime import UTC, datetime

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.dialects import mysql

db = SQLAlchemy()

# MySQL's plain DATETIME rounds to whole seconds; fsp=6 keeps microseconds.
UtcDateTime = db.DateTime().with_variant(mysql.DATETIME(fsp=6), "mysql")

# as_ci: accents matter ("Má" != "Mã"), letter case does not ("Test" == "test").
MYSQL_TABLE = {
    "mysql_engine": "InnoDB",
    "mysql_charset": "utf8mb4",
    "mysql_collate": "utf8mb4_0900_as_ci",
}


def utcnow() -> datetime:
    """Naive UTC timestamp (the database stores datetimes without timezone)."""
    return datetime.now(UTC).replace(tzinfo=None)


class Deck(db.Model):
    __table_args__ = MYSQL_TABLE

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, unique=True)
    description = db.Column(db.Text, default="")
    cards = db.relationship(
        "Card", back_populates="deck", cascade="all, delete-orphan", lazy="dynamic"
    )

    def due_count(self, now: datetime | None = None) -> int:
        return self.cards.filter(Card.due <= (now or utcnow())).count()


class Card(db.Model):
    __table_args__ = MYSQL_TABLE

    id = db.Column(db.Integer, primary_key=True)
    deck_id = db.Column(db.Integer, db.ForeignKey("deck.id"), nullable=False, index=True)
    word = db.Column(db.String(200), nullable=False)
    meaning = db.Column(db.String(500), nullable=False)
    phonetic = db.Column(db.String(200), default="")
    example = db.Column(db.Text, default="")

    # Spaced-repetition state (see srs.py)
    ease = db.Column(db.Double, nullable=False, default=2.5)
    interval_days = db.Column(db.Integer, nullable=False, default=0)
    repetitions = db.Column(db.Integer, nullable=False, default=0)
    due = db.Column(UtcDateTime, nullable=False, default=utcnow, index=True)

    deck = db.relationship("Deck", back_populates="cards")


class AppMeta(db.Model):
    """Small facts about the database itself, e.g. that first-run setup is done."""

    __table_args__ = MYSQL_TABLE

    name = db.Column(db.String(50), primary_key=True)
    value = db.Column(db.String(200), nullable=False)
```

Những dòng mới:

- `with_variant(mysql.DATETIME(fsp=6), "mysql")`: dùng `DATETIME(6)` trên MySQL, còn SQLite vẫn dùng kiểu cũ. `fsp` là số chữ số lẻ của giây.
- `db.Double` thay `db.Float`: thành `DOUBLE` 8 byte trên MySQL.
- `__table_args__ = MYSQL_TABLE`: các khoá bắt đầu bằng `mysql_` chỉ có tác dụng trên MySQL, SQLite bỏ qua. Ghi collation ở đây để bảng luôn đúng, kể cả khi ai đó quên ghi lúc `CREATE DATABASE`.
- `InnoDB`: bộ máy lưu trữ hỗ trợ transaction và khoá ngoại.
- `AppMeta`: bảng nhỏ lưu thông tin về chính database, dùng ở bước 2.

## Bước 2: Bỏ `PRAGMA` trong `src/english_study/seed.py`

> **Là gì?** Thay số `user_version` của file SQLite bằng một dòng trong bảng `app_meta`.
>
> **Vì sao cần?** Dấu "đã tạo dữ liệu mẫu" giúp bộ mẫu không quay lại sau khi người dùng xoá hết. Lưu vào bảng thì database nào cũng làm được.

Phần đầu file (bỏ `from sqlalchemy import text`):

```python
from .models import AppMeta, Card, Deck, db

SAMPLE_DECK_NAME = "Từ vựng cơ bản"

# This row in app_meta marks that first-run setup already happened,
# so deleting every deck does not bring the sample deck back.
SEEDED_KEY = "sample_deck_seeded"
```

Hàm `import_csv` giữ nguyên. Thay hàm cuối file:

```python
def seed_sample_deck_once() -> None:
    if db.session.get(AppMeta, SEEDED_KEY) is not None:
        return
    # Databases created before the marker existed already have their decks.
    if db.session.query(Deck.id).first() is None:
        deck = Deck(name=SAMPLE_DECK_NAME, description="20 từ thông dụng để bắt đầu")
        db.session.add(deck)
        csv_text = (
            resources.files("english_study.data").joinpath("sample_words.csv").read_text("utf-8")
        )
        import_csv(deck, csv_text)
    db.session.add(AppMeta(name=SEEDED_KEY, value="1"))
    db.session.commit()
```

- `db.session.get(AppMeta, SEEDED_KEY)`: tìm theo khoá chính, trả về `None` nếu chưa có.
- Bộ mẫu và dấu `app_meta` nằm trong **cùng một `commit()`**: hoặc lưu cả hai, hoặc không lưu gì.

### Người đang có file SQLite cũ thì sao?

File cũ chưa có bảng `app_meta`. `create_all()` sẽ tạo thêm bảng này; các bảng cũ không bị đổi. Vì đã có sẵn bộ thẻ, hàm chỉ ghi dấu, không thêm bộ mẫu. Ngoại lệ duy nhất: ai đã xoá **hết** bộ thẻ sẽ thấy bộ mẫu xuất hiện lại đúng một lần.

> `create_all()` chỉ **tạo bảng còn thiếu**, không sửa bảng đã có. Nếu bạn đã lỡ tạo bảng trên MySQL bằng model cũ, hãy `DROP DATABASE english_study;` rồi tạo lại.

## ✅ Kiểm tra

```bash
uv run pytest            # tất cả xanh, gồm test_sample_deck_is_seeded_only_once
uv run ruff check .
uv run english-study     # SQLite: dữ liệu cũ còn nguyên
```

Xem SQL sẽ chạy trên MySQL (không cần kết nối):

```bash
uv run python -c "from sqlalchemy.schema import CreateTable; from sqlalchemy.dialects import mysql; from english_study.models import Card; print(CreateTable(Card.__table__).compile(dialect=mysql.dialect()))"
```

Phải thấy `ease DOUBLE`, `due DATETIME(6)` và `COLLATE utf8mb4_0900_as_ci`.

Chạy app trên MySQL cần phần 11a, nên sẽ kiểm tra ở phần 11e.

```bash
git add src && git commit -m "Phần 11b: model và seed chạy được trên MySQL"
git push -u origin phan-11b-model-seed
```

## 🧠 Ghi nhớ

- ORM giảm khác biệt giữa các database nhưng không xoá hết: kiểu dữ liệu, collation và lệnh riêng vẫn phải để ý.
- `with_variant` cho phép một cột có kiểu khác nhau theo từng database.
- `create_all()` không phải công cụ migration.

## 💬 Câu hỏi tự kiểm tra

- `ai_ci` và `as_ci` khác nhau thế nào? Vì sao tiếng Việt cần `as_ci`?
- Vì sao dấu "đã seed" phải commit cùng lúc với bộ mẫu?
- Nếu muốn thêm cột vào bảng `card` đã có dữ liệu, `create_all()` có làm được không?
