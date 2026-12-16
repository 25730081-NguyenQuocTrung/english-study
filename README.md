# English Study

Ứng dụng web học tiếng Anh bằng **flashcard** (lặp lại ngắt quãng SM-2) và **quiz trắc nghiệm**.

Kiến trúc: Flask render giao diện HTML, mở bằng trình duyệt. Dữ liệu lưu trong SQLite trên máy.

## Cài đặt

Cần [uv](https://docs.astral.sh/uv/) (tự cài Python 3.12 nếu máy chưa có).

```bash
# macOS
brew install uv
# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"

uv sync
```

## Chạy

```bash
uv run english-study            # chạy server, mở http://127.0.0.1:5000 trong trình duyệt
uv run english-study --debug    # chế độ dev: tự reload khi sửa code, hiện trang lỗi chi tiết
uv run english-study --port 8000
uv run pytest                   # chạy test
uv run ruff check .             # lint
```

Lần chạy đầu tiên sẽ tạo bộ thẻ mẫu "Từ vựng cơ bản" (20 từ).

## Dữ liệu

| OS      | Vị trí database                                            |
|---------|------------------------------------------------------------|
| macOS   | `~/Library/Application Support/EnglishStudy/english_study.db` |
| Windows | `%LOCALAPPDATA%\EnglishStudy\english_study.db`             |

Đặt biến môi trường `ENGLISH_STUDY_DB=/đường/dẫn/khác.db` để dùng file khác.

## Cấu trúc

```
src/english_study/
  __init__.py      create_app(): khởi tạo Flask, DB, seed dữ liệu mẫu
  config.py        đường dẫn dữ liệu theo từng OS
  models.py        Deck, Card (kèm trạng thái ôn tập)
  srs.py           thuật toán SM-2 (không phụ thuộc Flask, dễ test)
  quiz.py          sinh câu hỏi trắc nghiệm
  routes.py        các trang: danh sách bộ thẻ, học flashcard, quiz
  manage.py        tạo/sửa/xoá bộ thẻ và thẻ
  seed.py          import CSV, bộ thẻ mẫu
  server.py        entry point, chạy server web
  data/            sample_words.csv
  templates/ static/
tests/
```

## Hướng phát triển tiếp

- Import CSV và dán nhiều thẻ một lúc từ giao diện
- Phát âm (text-to-speech) bằng Web Speech API
- Thống kê tiến độ học, chuỗi ngày học liên tiếp
- Migration DB (Flask-Migrate) khi schema bắt đầu thay đổi
