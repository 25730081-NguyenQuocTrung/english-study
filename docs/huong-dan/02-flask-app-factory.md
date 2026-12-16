# Phần 02: Flask app đầu tiên (App factory + Blueprint)

**Mục tiêu:** chạy được trang "Hello" trong trình duyệt, theo đúng cấu trúc mà app hoàn chỉnh sẽ dùng.

## Kiến thức trước khi làm

- **Route**: gắn một URL với một hàm Python. `@bp.get("/")` nghĩa là "khi có GET tới `/`, gọi hàm bên dưới".
- **Blueprint**: một "nhóm route" có tên. Ứng dụng có 2 nhóm: `main` (học) và `manage` (quản lý). Tên nhóm dùng trong `url_for("main.index")`.
- **App factory**: thay vì tạo `app = Flask(...)` ở cấp module, ta viết hàm `create_app()` trả về app.
  Lợi ích: test có thể gọi `create_app({...cấu hình test...})` để có app riêng, DB riêng.

## Bước 1: Blueprint đầu tiên: `src/english_study/routes.py`

> **Là gì?** Blueprint là một nhóm route (URL → hàm Python). Đây là trang web đầu tiên của app.
>
> **Vì sao cần?** Cần một route để có thứ hiển thị trong trình duyệt. Dùng Blueprint ngay từ đầu (thay vì gắn route thẳng vào app) để sau này chia route thành nhiều file theo chức năng mà không phải sửa lại cấu trúc.

```python
from flask import Blueprint

bp = Blueprint("main", __name__)


@bp.get("/")
def index():
    return "<h1>Xin chào English Study</h1>"
```

## Bước 2: App factory: `src/english_study/__init__.py`

> **Là gì?** Hàm `create_app()` tạo và lắp ráp ứng dụng Flask: cấu hình, blueprint, database.
>
> **Vì sao cần?** Đây là "điểm lắp ráp" duy nhất của app. Viết thành hàm thay vì biến toàn cục để có thể tạo **nhiều app với cấu hình khác nhau**: app thật dùng DB thật, app cho test dùng DB tạm trong RAM (phần 09).

```python
"""English Study: flashcard + quiz web app (Flask + SQLite)."""

from flask import Flask


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY="dev-local-only",
    )
    if test_config:
        app.config.update(test_config)

    from .routes import bp

    app.register_blueprint(bp)

    return app
```

Giải thích:

- `Flask(__name__)`: Flask dùng tên package để tìm thư mục `templates/` và `static/` cạnh nó.
- `SECRET_KEY`: Flask dùng để **ký** cookie session (cần cho `flash()` ở phần 06). App chạy cục bộ nên dùng giá trị cố định; app public phải dùng khoá bí mật ngẫu nhiên.
- `test_config` ghi đè cấu hình mặc định khi chạy test.
- Import `routes` **bên trong** hàm để tránh import vòng (circular import) khi các module sau này import lẫn nhau.

## Bước 3: Điểm khởi chạy: `src/english_study/server.py`

> **Là gì?** File chứa hàm `main()`: đọc tham số dòng lệnh và chạy server web.
>
> **Vì sao cần?** `create_app()` chỉ tạo app, chưa chạy. Cần một chỗ khởi động server và cho người dùng chọn cổng, bật chế độ debug. Tách riêng file này để phần lắp ráp app (`__init__.py`) không phụ thuộc cách chạy.

Thay nội dung file tạm ở phần 01 bằng bản hoàn chỉnh:

```python
"""Entry point: run English Study as a local web app.

english-study              # http://127.0.0.1:5000
english-study --debug      # auto-reload and error pages while developing
english-study --port 8000
"""

import argparse

from . import create_app


def main() -> None:
    parser = argparse.ArgumentParser(prog="english-study")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--debug", action="store_true", help="tự reload khi sửa code (dev)")
    args = parser.parse_args()

    app = create_app()
    app.run(host="127.0.0.1", port=args.port, debug=args.debug)


if __name__ == "__main__":
    main()
```

- `argparse` đọc tham số dòng lệnh (`--debug`, `--port 8000`); `uv run english-study --help` in ra hướng dẫn tự động.
- `debug=args.debug`: khi bật, tự reload khi sửa code và hiện trang lỗi chi tiết (có cả console chạy Python trong trình duyệt).
  **Chỉ dùng khi phát triển**, vì vậy mặc định tắt.
- `host="127.0.0.1"`: chỉ máy mình truy cập được, an toàn hơn `0.0.0.0` (mở cho cả mạng LAN).
- `app.run()` dùng **server phát triển** của Flask (Werkzeug). Nó in cảnh báo "Do not use it in a production deployment":
  với app chạy cho một người trên máy mình thì đủ; muốn đưa lên Internet cần server WSGI như gunicorn (xem phần 10).

> Cách khác không cần `server.py`: `uv run flask --app english_study run --debug`. Flask tự tìm hàm `create_app`.
> Dự án dùng `server.py` để có lệnh ngắn `english-study`.

## ✅ Kiểm tra

```bash
uv run english-study --debug
```

Mở http://127.0.0.1:5000 → thấy "Xin chào English Study". Sửa chữ trong `routes.py`, lưu, refresh: server tự reload.

> macOS: nếu cổng 5000 bị AirPlay chiếm, dùng `uv run english-study --debug --port 5001`.

```bash
git add . && git commit -m "Phần 02: Flask app factory"
```

## 🧠 Ghi nhớ

- App factory + Blueprint là cấu trúc chuẩn của app Flask có nhiều hơn một file.
- `url_for("tên_blueprint.tên_hàm")` sinh URL từ tên endpoint: đổi URL một chỗ, mọi link tự cập nhật.

## 💬 Câu hỏi tự kiểm tra

- Tại sao không viết `app = Flask(__name__)` ở đầu file cho đơn giản?
- `SECRET_KEY` dùng để làm gì?
