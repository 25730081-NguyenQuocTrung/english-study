# Phần 03a: Cơ sở dữ liệu, model `Deck` (bộ thẻ)

**Mục tiêu:** kết nối SQLite qua SQLAlchemy, tạo bảng đầu tiên `deck`, lưu file DB đúng thư mục dữ liệu của từng hệ điều hành.
Phần 03b sẽ thêm bảng `card` và nối hai bảng với nhau.

## Kiến thức trước khi làm

- **SQLite**: database nằm gọn trong **một file**, không cần cài server. Rất hợp với app chạy trên máy cá nhân.
- **ORM** (Object-Relational Mapping): mỗi **class** ↔ một **bảng**, mỗi **đối tượng** ↔ một **dòng**, mỗi **thuộc tính** ↔ một **cột**.

```
deck
┌────┬──────────────────┬──────────────────────┐
│ id │ name             │ description          │
├────┼──────────────────┼──────────────────────┤
│ 1  │ Từ vựng cơ bản   │ 20 từ thông dụng...  │
│ 2  │ IELTS Writing    │                      │
└────┴──────────────────┴──────────────────────┘
```

## Bước 1: Đường dẫn database: `src/english_study/config.py`

> **Là gì?** Hàm xác định file database nằm ở đâu trên máy.
>
> **Vì sao cần?** App cần một chỗ cố định, an toàn để lưu dữ liệu học của người dùng. Mỗi hệ điều hành có quy ước thư mục dữ liệu riêng; viết sẵn đường dẫn cứng sẽ chạy sai trên máy khác.

```python
"""Where the app keeps its data, per OS.

macOS:   ~/Library/Application Support/EnglishStudy/english_study.db
Windows: %LOCALAPPDATA%\\EnglishStudy\\english_study.db
Override with the ENGLISH_STUDY_DB environment variable (a file path).
"""

import os
from pathlib import Path

from platformdirs import user_data_dir

APP_NAME = "EnglishStudy"


def database_path() -> Path:
    override = os.environ.get("ENGLISH_STUDY_DB")
    if override:
        path = Path(override).expanduser()
    else:
        path = Path(user_data_dir(APP_NAME, appauthor=False)) / "english_study.db"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def default_database_uri() -> str:
    return f"sqlite:///{database_path().as_posix()}"
```

- **Không** lưu DB cạnh mã nguồn: tách **dữ liệu** khỏi **code**. Xoá/clone lại repo, cài lại package không làm mất bài học;
  dữ liệu cũng không lỡ bị commit lên git. `platformdirs.user_data_dir` trả về thư mục dữ liệu chuẩn của mỗi OS.
- Biến môi trường `ENGLISH_STUDY_DB` cho phép đổi file (tiện khi thử nghiệm, demo).
- `mkdir(parents=True, exist_ok=True)`: tạo thư mục nếu chưa có, không lỗi nếu đã có.
- `as_posix()` đổi `\` thành `/` để URI đúng cả trên Windows.

## Bước 2: Model Deck: `src/english_study/models.py`

> **Là gì?** Class Python mô tả bảng `deck` trong database.
>
> **Vì sao cần?** App cần lưu bộ thẻ lâu dài, tắt app mở lại vẫn còn. Khai báo bảng bằng class (ORM) cho phép thao tác dữ liệu bằng Python thay vì viết SQL, ít lỗi và dễ đọc hơn.

### Deck là gì?

**Deck** (bộ thẻ) là **một nhóm thẻ từ vựng có chung chủ đề hoặc mục đích**, giống một xấp thẻ giấy bạn kẹp chung bằng dây thun.
Ví dụ: "Từ vựng cơ bản", "IELTS chủ đề môi trường", "Unit 5 – Giáo trình lớp 10".

Trong app, Deck là **đơn vị tổ chức** để học:

- Trang chủ liệt kê từng bộ, mỗi bộ có số thẻ cần ôn và thanh tiến độ riêng.
- Người dùng chọn **ôn** hoặc **làm quiz** theo từng bộ, không trộn lẫn mọi từ với nhau.
- Mỗi thẻ (Card, phần 03b) thuộc đúng một bộ; xoá bộ thì thẻ bên trong cũng bị xoá theo.

Bản thân Deck chỉ chứa **thông tin nhận diện** (tên, mô tả). Mọi thứ liên quan đến việc học (từ, nghĩa, lịch ôn) nằm ở Card.

### Các thuộc tính của Deck

| Thuộc tính | Kiểu Python → kiểu SQL | Bắt buộc? | Ràng buộc | Ví dụ giá trị | Ai đặt giá trị | Dùng ở đâu |
|-----------|------------------------|-----------|-----------|---------------|----------------|------------|
| `id` | `int` → `INTEGER` | Có (tự sinh) | Khoá chính, duy nhất, không đổi | `1`, `2`, `3` | **Database** tự tăng khi thêm bộ mới | Trong URL (`/decks/1`), để Card trỏ tới bộ (`card.deck_id`) |
| `name` | `str` → `VARCHAR(120)` | Có | Tối đa 120 ký tự; **không trùng** bộ khác | `"Từ vựng cơ bản"` | **Người dùng** nhập ở form "Tạo bộ thẻ" / "Đổi tên" | Tiêu đề trang chủ, thanh trên cùng, tiêu đề trang ôn/quiz |
| `description` | `str` → `TEXT` | Không | Không giới hạn độ dài; mặc định `""` | `"20 từ thông dụng để bắt đầu"` hoặc `""` | **Người dùng** (có thể bỏ trống) | Dòng chữ nhỏ dưới tên bộ ở trang chủ và trang bộ thẻ |

Giải thích từng thuộc tính:

- **`id`**: "số chứng minh thư" của bộ thẻ. Tên có thể đổi, còn `id` thì không bao giờ đổi, nên mọi liên kết (URL, khoá ngoại của Card) đều dùng `id`
  thay vì tên. Ta **không** tự gán `id` khi tạo: `Deck(name="IELTS")` rồi `commit()` thì SQLite tự cấp số tiếp theo.
- **`name`**: thứ người dùng nhìn thấy và dùng để phân biệt các bộ, vì vậy:
  - **Bắt buộc** (`nullable=False`): một bộ không tên thì không thể chọn trên trang chủ.
  - **Duy nhất** (`unique=True`): hai bộ cùng tên "IELTS" sẽ gây nhầm lẫn. Phần 06 kiểm tra thêm **không phân biệt hoa thường**
    ("ielts" cũng bị coi là trùng "IELTS"), vì ràng buộc `UNIQUE` của database phân biệt hoa thường.
  - **Giới hạn 120 ký tự** (`String(120)`): đủ cho một cái tên, không làm vỡ giao diện. (SQLite thực tế không cắt chuỗi dài; giới hạn
    thật được kiểm tra ở phần 06.)
- **`description`**: ghi chú tuỳ ý, ví dụ nguồn từ vựng hay mục tiêu học. Dùng `Text` vì không đoán trước độ dài.
  `default=""` để khi không nhập, giá trị là chuỗi rỗng thay vì `None`, template chỉ cần `{% if deck.description %}`.

**Những gì Deck không lưu, và vì sao:** số thẻ, số thẻ cần ôn, phần trăm đã học **không** phải là cột. Các con số này thay đổi liên tục
(mỗi lần ôn, mỗi phút trôi qua lại có thẻ đến hạn), nên được **tính khi cần** từ bảng `card` (phần 03b, 05). Lưu sẵn sẽ dễ bị lệch với dữ liệu thật.

### Câu SQL tương ứng

Đây là câu lệnh SQLAlchemy tự sinh ra từ class `Deck` (bạn không phải viết, nhưng nên hiểu):

```sql
CREATE TABLE deck (
    id INTEGER NOT NULL,
    name VARCHAR(120) NOT NULL,
    description TEXT,
    PRIMARY KEY (id),
    UNIQUE (name)
)
```

Để ý `default=""` không xuất hiện trong SQL: đó là giá trị mặc định do **Python (SQLAlchemy)** điền khi tạo đối tượng, không phải do database.

### Viết code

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
```

| Chi tiết | Ý nghĩa |
|----------|---------|
| `db = SQLAlchemy()` | Tạo đối tượng DB **chưa gắn app**; gắn sau bằng `db.init_app(app)` (hợp với app factory). |
| `class Deck(db.Model)` | Tên bảng tự sinh từ tên class: `deck`. |
| `primary_key=True` | Khoá chính, SQLite tự tăng 1, 2, 3... |
| `db.String(120)` / `db.Text` | Chuỗi ngắn có giới hạn / văn bản dài. |
| `nullable=False` | Bắt buộc có giá trị. |
| `unique=True` | DB cấm 2 bộ thẻ trùng tên. |
| `default=""` | Không truyền mô tả thì lưu chuỗi rỗng. |
| `utcnow()` | Chưa dùng ở đây; phần 03b cần nó cho lịch ôn. Luôn lưu giờ **UTC**, bỏ thông tin múi giờ vì SQLite không lưu nó. |

## Bước 3: Gắn DB vào app: sửa `__init__.py`

> **Là gì?** Kết nối database với app và tự tạo bảng khi khởi động.
>
> **Vì sao cần?** Model chỉ là bản mô tả; phải gắn vào app để Flask biết dùng file DB nào. `create_all()` tạo bảng lần đầu chạy, người dùng không phải tự chạy SQL tạo bảng.

```python
"""English Study: flashcard + quiz web app (Flask + SQLite)."""

from flask import Flask

from .config import default_database_uri
from .models import db


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY="dev-local-only",
        SQLALCHEMY_DATABASE_URI=default_database_uri(),
    )
    if test_config:
        app.config.update(test_config)

    db.init_app(app)

    from .routes import bp

    app.register_blueprint(bp)

    with app.app_context():
        db.create_all()

    return app
```

- `db.create_all()` tạo bảng **nếu chưa có** (không xoá dữ liệu cũ). Nó cần **app context** để biết dùng DB nào, nên đặt trong `with app.app_context():`.

## ✅ Kiểm tra bằng Flask shell

```bash
ENGLISH_STUDY_DB=./thu.db uv run flask --app english_study shell
```

```python
>>> from english_study.models import db, Deck
>>> db.session.add(Deck(name="Thử"))
>>> db.session.commit()
>>> Deck.query.all()
[<Deck 1>]
>>> Deck.query.first().name
'Thử'
>>> db.session.add(Deck(name="Thử"))
>>> db.session.commit()          # IntegrityError: UNIQUE constraint failed: deck.name
>>> db.session.rollback()        # huỷ thay đổi lỗi
```

Xem bảng do SQLAlchemy tạo ra:

```bash
sqlite3 thu.db ".schema deck"
```

Bạn sẽ thấy câu `CREATE TABLE deck (...)` tương ứng từng `db.Column`. Xong xoá `thu.db`.

```bash
git add . && git commit -m "Phần 03a: database và model Deck"
```

## 🧠 Ghi nhớ

- **Session** = "giỏ hàng" thay đổi: `add()` bỏ vào, `commit()` ghi xuống DB một lần (giao dịch), `rollback()` bỏ hết.
- Ràng buộc ở DB (`nullable=False`, `unique`) là **lớp bảo vệ cuối**; phần 06 sẽ validate trước để báo lỗi thân thiện.

## 💬 Câu hỏi tự kiểm tra

- ORM giúp gì so với viết SQL thủ công?
- Vì sao database không nằm trong thư mục dự án?
- Vì sao `db.create_all()` phải nằm trong `app.app_context()`?
