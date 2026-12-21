# Phần 11a: Kết nối MySQL (Thành viên 1)

**Mục tiêu:** app đọc địa chỉ database từ biến môi trường `DATABASE_URL`; không đặt thì dùng SQLite như cũ.

> **Nhánh:** `phan-11a-ket-noi`. **File của bạn:** `config.py`, `__init__.py`, `tests/test_config.py`.
> **Điều kiện:** đã xong bước 1–3 của [phần 11](11-mysql-phan-cong.md).

## Kiến thức trước khi làm

SQLAlchemy biết phải nối tới đâu nhờ một **URL**:

```
mysql+pymysql://english_study:mat_khau@127.0.0.1:3306/english_study?charset=utf8mb4
└─┬─┘ └──┬──┘   └─────┬─────┘ └──┬───┘ └───┬───┘ └─┬┘ └─────┬─────┘ └──────┬──────┘
loại DB driver      user      mật khẩu    máy     cổng   database      bảng mã ký tự
```

**Biến môi trường** là giá trị đặt bên ngoài code. Mật khẩu để ở đó thì không bị đẩy lên GitHub, và mỗi máy dùng giá trị riêng mà không phải sửa code.

## Bước 1: Đọc `DATABASE_URL`: `src/english_study/config.py`

> **Là gì?** Hàm `default_database_uri()` ưu tiên `DATABASE_URL`, không có thì trả về đường dẫn SQLite.
>
> **Vì sao cần?** Đây là chỗ duy nhất quyết định app dùng database nào. Phần còn lại của app không cần biết.

```python
"""Where the app keeps its data.

By default, a SQLite file in the per-OS data folder:
macOS:   ~/Library/Application Support/EnglishStudy/english_study.db
Windows: %LOCALAPPDATA%\\EnglishStudy\\english_study.db

Environment variables:
ENGLISH_STUDY_DB  another SQLite file path
DATABASE_URL      a full SQLAlchemy URL (e.g. MySQL); wins over the SQLite file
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
    url = os.environ.get("DATABASE_URL")
    if url:
        return url
    return f"sqlite:///{database_path().as_posix()}"
```

- `os.environ.get(...)` trả về `None` khi biến chưa đặt, thay vì báo lỗi.
- `if url:` coi chuỗi rỗng (`DATABASE_URL=`) cũng như chưa đặt.
- `database_path()` không đổi. Phần 11c dùng lại nó để tìm file SQLite cũ.

## Bước 2: Cấu hình kết nối: `src/english_study/__init__.py`

> **Là gì?** Bật `pool_pre_ping`.
>
> **Vì sao cần?** SQLAlchemy giữ sẵn vài kết nối để dùng lại (**connection pool**). MySQL tự đóng kết nối để không quá lâu (mặc định 8 giờ). Không kiểm tra trước thì sáng hôm sau mở app sẽ gặp lỗi `MySQL server has gone away`.

Sửa docstring đầu file và phần `app.config.from_mapping`:

```python
"""English Study: flashcard + quiz web app (Flask + SQLite or MySQL)."""
```

```python
    app.config.from_mapping(
        SECRET_KEY="dev-local-only",
        SQLALCHEMY_DATABASE_URI=default_database_uri(),
        # MySQL closes idle connections; check each one before reusing it.
        SQLALCHEMY_ENGINE_OPTIONS={"pool_pre_ping": True},
    )
```

## Bước 3: Viết test: `tests/test_config.py`

> **Là gì?** 3 test cho 3 trường hợp: không đặt, có đặt, đặt rỗng.
>
> **Vì sao cần?** Chọn nhầm database là lỗi khó thấy: app vẫn chạy nhưng dữ liệu nằm ở chỗ khác. Test này không cần MySQL.

```python
from english_study.config import default_database_uri

MYSQL_URL = "mysql+pymysql://user:secret@127.0.0.1:3306/english_study?charset=utf8mb4"


def test_uses_sqlite_file_by_default(monkeypatch, tmp_path):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("ENGLISH_STUDY_DB", str(tmp_path / "study.db"))
    uri = default_database_uri()
    assert uri.startswith("sqlite:///")
    assert uri.endswith("study.db")


def test_database_url_wins_over_sqlite_file(monkeypatch, tmp_path):
    monkeypatch.setenv("ENGLISH_STUDY_DB", str(tmp_path / "study.db"))
    monkeypatch.setenv("DATABASE_URL", MYSQL_URL)
    assert default_database_uri() == MYSQL_URL


def test_empty_database_url_means_sqlite(monkeypatch, tmp_path):
    monkeypatch.setenv("ENGLISH_STUDY_DB", str(tmp_path / "study.db"))
    monkeypatch.setenv("DATABASE_URL", "")
    assert default_database_uri().startswith("sqlite:///")
```

`monkeypatch` đặt biến môi trường tạm thời và tự trả lại như cũ khi test xong. `tmp_path` là thư mục tạm của pytest.

## ✅ Kiểm tra

```bash
uv run pytest            # tất cả xanh
uv run ruff check .
uv run english-study     # vẫn chạy với SQLite, thấy dữ liệu cũ
```

Thử kết nối MySQL thật:

```bash
uv run --env-file .env python -c "from sqlalchemy import create_engine, text; from english_study.config import default_database_uri as u; print(create_engine(u()).connect().scalar(text('SELECT VERSION()')))"
```

In ra `8.4.x` là phần của bạn đã xong.

> Nếu chạy `uv run --env-file .env english-study` lúc này, app sẽ lỗi cú pháp ở `PRAGMA user_version`. **Đúng như dự kiến**: đó là việc của phần 11b.

```bash
git add src tests && git commit -m "Phần 11a: kết nối MySQL qua DATABASE_URL"
git push -u origin phan-11a-ket-noi
```

## 🧠 Ghi nhớ

- Đổi database chỉ cần đổi URL, vì code nói chuyện với ORM chứ không nói chuyện trực tiếp với database.
- Cấu hình và mật khẩu nằm ở biến môi trường, không nằm trong code.
- Connection pool giữ kết nối để dùng lại; `pool_pre_ping` bỏ kết nối đã chết.

## 💬 Câu hỏi tự kiểm tra

- Chỉ ra từng thành phần trong URL kết nối MySQL.
- Nếu đặt cả `ENGLISH_STUDY_DB` và `DATABASE_URL` thì app dùng cái nào?
- Vì sao SQLite không gặp lỗi "server has gone away"?
