# Phần 03b: Model `Card` (thẻ) và quan hệ Deck ↔ Card

**Mục tiêu:** thêm bảng `card` chứa từ vựng và trạng thái ôn tập, nối với `deck` theo quan hệ **1-n**.

## Kiến thức trước khi làm

- **Quan hệ 1-n**: một Deck có nhiều Card; mỗi Card thuộc đúng một Deck qua cột **khoá ngoại** `deck_id`.

```
deck                          card
┌────┬──────┬─────────────┐   ┌────┬─────────┬──────┬─────────┬──────────┬─────────┬──────┬───────────────┬─────────────┬─────┐
│ id │ name │ description │◀──│ id │ deck_id │ word │ meaning │ phonetic │ example │ ease │ interval_days │ repetitions │ due │
└────┴──────┴─────────────┘ 1 └────┴─────────┴──────┴─────────┴──────────┴─────────┴──────┴───────────────┴─────────────┴─────┘ n
```

Bảng `card` có 2 nhóm cột:

- **Nội dung**: `word`, `meaning`, `phonetic` (phiên âm), `example` (câu ví dụ).
- **Trạng thái ôn tập** cho thuật toán SM-2 (phần 04): `ease`, `interval_days`, `repetitions`, `due` (thời điểm đến hạn ôn).

## Bước 1: Thêm class `Card` vào cuối `models.py`

> **Là gì?** Class mô tả bảng `card`: nội dung từ vựng và trạng thái ôn tập của từng thẻ.
>
> **Vì sao cần?** Thẻ là dữ liệu chính của app. Mỗi thẻ phải biết mình thuộc bộ nào (khoá ngoại) và khi nào cần ôn (các cột SM-2); thiếu chúng thì không làm được tính năng ôn tập.

### Card là gì?

**Card** (thẻ) là **một từ vựng cần học**, giống một tấm thẻ giấy: mặt trước ghi từ tiếng Anh, mặt sau ghi nghĩa và ví dụ.
Khác thẻ giấy ở chỗ mỗi Card còn **tự nhớ quá trình học của nó**: đã nhớ bao nhiêu lần, dễ hay khó, khi nào cần ôn lại.

Trong app, Card là **dữ liệu trung tâm**:

- Trang ôn hiển thị từng Card như một flashcard lật được (phần 07).
- Quiz lấy từ của Card làm câu hỏi, nghĩa của các Card trong cùng bộ làm đáp án (phần 08).
- Mỗi Card thuộc đúng **một** Deck; một Deck có thể có nhiều Card.

Thuộc tính của Card chia làm **3 nhóm**:

| Nhóm | Thuộc tính | Ai thay đổi |
|------|-----------|-------------|
| Nhận diện & liên kết | `id`, `deck_id` | Database / app |
| Nội dung từ vựng | `word`, `meaning`, `phonetic`, `example` | **Người dùng** nhập, sửa |
| Trạng thái ôn tập (SM-2) | `ease`, `interval_days`, `repetitions`, `due` | **Thuật toán** cập nhật sau mỗi lần ôn; người dùng không sửa trực tiếp |

### Nhóm 1: Nhận diện và liên kết

| Thuộc tính | Kiểu Python → SQL | Bắt buộc? | Ràng buộc | Ví dụ | Ý nghĩa |
|-----------|-------------------|-----------|-----------|-------|---------|
| `id` | `int` → `INTEGER` | Có (tự sinh) | Khoá chính | `42` | Mã định danh của thẻ, dùng trong URL `/cards/42/edit`, `/cards/42/review` |
| `deck_id` | `int` → `INTEGER` | Có | **Khoá ngoại** → `deck.id`; có index | `1` | Thẻ này thuộc bộ thẻ nào |

- `deck_id` chính là "sợi dây" nối thẻ với bộ. Thường ta không gán số này bằng tay mà viết `Card(deck=d, ...)`, SQLAlchemy tự điền `deck_id` khi lưu.
- Có **index** vì câu hỏi "lấy các thẻ của bộ X" được chạy ở hầu hết các trang.

### Nhóm 2: Nội dung từ vựng

| Thuộc tính | Kiểu Python → SQL | Bắt buộc? | Giới hạn (kiểm tra ở phần 06) | Ví dụ | Hiển thị ở đâu |
|-----------|-------------------|-----------|-------------------|-------|----------------|
| `word` | `str` → `VARCHAR(200)` | Có | 200 ký tự; **không trùng** trong cùng bộ | `"abandon"` | Mặt trước flashcard, câu hỏi quiz |
| `meaning` | `str` → `VARCHAR(500)` | Có | 500 ký tự | `"từ bỏ"` | Mặt sau flashcard, các đáp án quiz |
| `phonetic` | `str` → `VARCHAR(200)` | Không (mặc định `""`) | 200 ký tự | `"/əˈbæn.dən/"` | Dưới từ ở mặt trước, cạnh từ trong danh sách |
| `example` | `str` → `TEXT` | Không (mặc định `""`) | 1000 ký tự | `"They had to abandon the car in the snow."` | Mặt sau flashcard |

- **`word` và `meaning` bắt buộc** vì đó là tối thiểu để học: thiếu từ thì không có câu hỏi, thiếu nghĩa thì không có đáp án.
- **`phonetic`, `example` tuỳ chọn**: có thì học tốt hơn, nhưng không nên bắt người dùng nhập mới được thêm thẻ.
- **Không trùng từ trong cùng bộ**: quy tắc này kiểm tra ở **code** (phần 06), không phải ở database, vì "apple" được phép xuất hiện ở hai bộ khác nhau.
  Ràng buộc `unique=True` trên cột `word` sẽ cấm cả trường hợp đó.

### Nhóm 3: Trạng thái ôn tập (cho thuật toán SM-2, phần 04)

| Thuộc tính | Kiểu Python → SQL | Giá trị ban đầu | Ý nghĩa | Ví dụ |
|-----------|-------------------|-----------------|---------|-------|
| `ease` | `float` → `FLOAT` | `2.5` | **Độ dễ** của thẻ với *bạn*: hệ số nhân khoảng cách ôn. Cao → khoảng cách giãn nhanh; tối thiểu `1.3` | `2.6` (từ dễ), `1.5` (từ hay quên) |
| `interval_days` | `int` → `INTEGER` | `0` | **Khoảng cách** (số ngày) đã dùng ở lần lên lịch gần nhất; lần sau nhân với `ease` | `6` |
| `repetitions` | `int` → `INTEGER` | `0` | Số lần **nhớ liên tiếp**; bấm "Quên" thì về `0` | `3` |
| `due` | `datetime` → `DATETIME` | Thời điểm tạo thẻ (giờ UTC) | **Thời điểm đến hạn ôn**. Thẻ có `due <= bây giờ` là thẻ cần ôn; có index | `2026-12-21 09:30` |

- Cả 4 cột **bắt buộc** (`nullable=False`) và có giá trị mặc định, nên thẻ mới luôn có trạng thái hợp lệ mà người dùng không cần biết đến chúng.
- `due` mặc định là "bây giờ" nên **thẻ mới thêm vào cần ôn ngay**.
- `repetitions > 0` được dùng để đếm số từ "đã học" trên thanh tiến độ ở trang chủ.
- Index trên `due` giúp truy vấn quan trọng nhất của app, "thẻ nào đến hạn?", chạy nhanh.

**Một thẻ thay đổi qua các lần ôn** (tạo lúc 9:00 ngày 1/12):

| Sự kiện | `ease` | `interval_days` | `repetitions` | `due` |
|---------|--------|-----------------|---------------|-------|
| Vừa tạo | 2.5 | 0 | 0 | 1/12 9:00 (đến hạn ngay) |
| Ôn, bấm "Nhớ" | 2.5 | 1 | 1 | 2/12 |
| Ôn, bấm "Nhớ" | 2.5 | 6 | 2 | 8/12 |
| Ôn, bấm "Dễ" | 2.6 | 16 | 3 | 24/12 |
| Ôn, bấm "Quên" | 2.4 | 0 | 0 | sau 10 phút |

Vì trạng thái nằm ngay trong thẻ, sửa từ hay nghĩa (phần 06) **không** làm mất tiến độ; muốn học lại từ đầu thì đặt 4 cột về giá trị ban đầu (nút "Học lại từ đầu").

### Câu SQL tương ứng

SQLAlchemy sinh ra từ class `Card`:

```sql
CREATE TABLE card (
    id INTEGER NOT NULL,
    deck_id INTEGER NOT NULL,
    word VARCHAR(200) NOT NULL,
    meaning VARCHAR(500) NOT NULL,
    phonetic VARCHAR(200),
    example TEXT,
    ease FLOAT NOT NULL,
    interval_days INTEGER NOT NULL,
    repetitions INTEGER NOT NULL,
    due DATETIME NOT NULL,
    PRIMARY KEY (id),
    FOREIGN KEY(deck_id) REFERENCES deck (id)
)
CREATE INDEX ix_card_deck_id ON card (deck_id)
CREATE INDEX ix_card_due ON card (due)
```

Để ý:

- `index=True` sinh ra 2 câu `CREATE INDEX` riêng.
- Các giá trị mặc định (`2.5`, `0`, `utcnow`) không có trong SQL: Python điền chúng khi tạo đối tượng.
- SQLite mặc định **không tự kiểm tra** khoá ngoại (phải bật `PRAGMA foreign_keys=ON`). App không bật, nên việc thẻ luôn trỏ tới bộ có thật
  được đảm bảo bằng code: thẻ chỉ được tạo qua một bộ đã tồn tại, và xoá bộ thì xoá luôn thẻ của nó (phần 06).

### Viết code

```python
class Card(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    deck_id = db.Column(db.Integer, db.ForeignKey("deck.id"), nullable=False, index=True)
    word = db.Column(db.String(200), nullable=False)
    meaning = db.Column(db.String(500), nullable=False)
    phonetic = db.Column(db.String(200), default="")
    example = db.Column(db.Text, default="")

    # Spaced-repetition state (see srs.py)
    ease = db.Column(db.Float, nullable=False, default=2.5)
    interval_days = db.Column(db.Integer, nullable=False, default=0)
    repetitions = db.Column(db.Integer, nullable=False, default=0)
    due = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)

    deck = db.relationship("Deck", back_populates="cards")
```

| Chi tiết | Ý nghĩa |
|----------|---------|
| `db.ForeignKey("deck.id")` | Khoá ngoại: `deck_id` phải là `id` của một dòng trong bảng `deck`. |
| `index=True` trên `deck_id`, `due` | Tăng tốc truy vấn hay dùng nhất: "thẻ đến hạn của bộ X". |
| `ease=2.5`, `interval_days=0`, `repetitions=0` | Giá trị khởi đầu của SM-2 cho thẻ mới. |
| `default=utcnow` | Truyền **hàm** (không có `()`), mỗi thẻ mới gọi hàm lúc được lưu → thẻ mới **đến hạn ôn ngay**. Nếu viết `utcnow()` thì mọi thẻ dùng chung một thời điểm lúc khởi động app (lỗi hay gặp). |
| `deck = db.relationship(...)` | Không phải cột, mà là thuộc tính tiện lợi: `card.deck` trả về đối tượng Deck. |

## Bước 2: Bổ sung chiều ngược lại vào `Deck`

> **Là gì?** Thêm vào `Deck` thuộc tính `cards` (danh sách thẻ của bộ) và hàm đếm thẻ đến hạn.
>
> **Vì sao cần?** Khi có bộ thẻ, ta hay cần hỏi "bộ này có những thẻ nào, bao nhiêu thẻ cần ôn". Khai báo quan hệ hai chiều giúp viết `deck.cards` thay vì tự viết truy vấn lọc theo `deck_id` ở khắp nơi.

Sửa class `Deck` thành:

```python
class Deck(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, unique=True)
    description = db.Column(db.Text, default="")
    cards = db.relationship(
        "Card", back_populates="deck", cascade="all, delete-orphan", lazy="dynamic"
    )

    def due_count(self, now: datetime | None = None) -> int:
        return self.cards.filter(Card.due <= (now or utcnow())).count()
```

| Chi tiết | Ý nghĩa |
|----------|---------|
| `back_populates` | Hai `relationship` trỏ vào nhau: `deck.cards` ↔ `card.deck` luôn đồng bộ. |
| `"Card"` dạng chuỗi | Class `Card` được định nghĩa **sau** `Deck`, nên tham chiếu bằng tên; SQLAlchemy tự tìm lúc chạy. |
| `cascade="all, delete-orphan"` | Thẻ bị gỡ khỏi bộ thì bị xoá theo. |
| `lazy="dynamic"` | `deck.cards` là một **câu truy vấn**, chưa tải dữ liệu. Có thể `.filter()`, `.count()`, `.order_by()` tiếp; DB làm việc đếm thay vì Python. |
| `due_count()` | Đếm thẻ có `due <= bây giờ`, tức là cần ôn. Nhận `now` làm tham số để cả trang dùng chung một mốc thời gian. |

> `relationship` không thêm cột vào bảng `deck`, nên bảng cũ không phải thay đổi. `db.create_all()` sẽ tự tạo bảng `card` mới
> ở lần chạy sau. Lưu ý: `create_all` chỉ **tạo bảng chưa có**, không sửa bảng đã tồn tại. Khi đổi cột thật sự cần migration
> (Flask-Migrate), xem "Hướng phát triển" ở phần 10.

## Bước 3: `models.py` hoàn chỉnh

> **Là gì?** Toàn bộ file `models.py` sau khi ghép hai bước trên.
>
> **Vì sao cần?** Code được xây qua nhiều bước nên dễ sót hoặc đặt sai chỗ. Đối chiếu với bản hoàn chỉnh để chắc chắn trước khi các phần sau dựa vào nó.

So lại với bản của bạn:

```python
from datetime import UTC, datetime

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def utcnow() -> datetime:
    """Naive UTC timestamp (SQLite stores datetimes without timezone)."""
    return datetime.now(UTC).replace(tzinfo=None)


class Deck(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, unique=True)
    description = db.Column(db.Text, default="")
    cards = db.relationship(
        "Card", back_populates="deck", cascade="all, delete-orphan", lazy="dynamic"
    )

    def due_count(self, now: datetime | None = None) -> int:
        return self.cards.filter(Card.due <= (now or utcnow())).count()


class Card(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    deck_id = db.Column(db.Integer, db.ForeignKey("deck.id"), nullable=False, index=True)
    word = db.Column(db.String(200), nullable=False)
    meaning = db.Column(db.String(500), nullable=False)
    phonetic = db.Column(db.String(200), default="")
    example = db.Column(db.Text, default="")

    # Spaced-repetition state (see srs.py)
    ease = db.Column(db.Float, nullable=False, default=2.5)
    interval_days = db.Column(db.Integer, nullable=False, default=0)
    repetitions = db.Column(db.Integer, nullable=False, default=0)
    due = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)

    deck = db.relationship("Deck", back_populates="cards")
```

## ✅ Kiểm tra bằng Flask shell

```bash
ENGLISH_STUDY_DB=./thu.db uv run flask --app english_study shell
```

```python
>>> from english_study.models import db, Deck, Card
>>> d = Deck(name="Động vật")
>>> db.session.add(d)
>>> db.session.add(Card(deck=d, word="cat", meaning="con mèo"))   # gán đối tượng, không cần biết id
>>> db.session.add(Card(deck=d, word="dog", meaning="con chó"))
>>> db.session.commit()
>>> d.cards.count()
2
>>> d.due_count()                       # thẻ mới đến hạn ngay
2
>>> c = Card.query.filter_by(word="cat").first()
>>> c.deck.name, c.deck_id, c.ease, c.repetitions
('Động vật', 1, 2.5, 0)
>>> print(d.cards.filter(Card.word.like("c%")))   # xem câu SQL mà ORM sinh ra
```

Dòng cuối cho thấy `lazy="dynamic"` thật sự là một câu truy vấn SQL chưa chạy. Xong xoá `thu.db`.

```bash
git add . && git commit -m "Phần 03b: model Card và quan hệ 1-n"
```

## 🧠 Ghi nhớ

- Khoá ngoại nằm ở phía **"n"** (`card.deck_id`), `relationship` có ở cả hai phía để truy cập thuận tiện.
- Lưu trạng thái ôn tập ngay trong bảng `card` → mỗi thẻ tự biết khi nào cần ôn, truy vấn "thẻ đến hạn" chỉ là `WHERE due <= now`.

## 💬 Câu hỏi tự kiểm tra

- Khoá ngoại đặt ở bảng nào trong quan hệ 1-n? Vì sao?
- `default=utcnow` khác `default=utcnow()` thế nào?
- `lazy="dynamic"` khác cách mặc định thế nào, lợi gì?
- Vì sao lưu thời gian dạng UTC?
