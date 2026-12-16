# Phần 00: Tổng quan kiến trúc

**Mục tiêu:** hiểu bức tranh toàn cảnh trước khi gõ dòng code đầu tiên.

## 1. Ứng dụng chạy như thế nào?

```
┌──────────────────────── Máy của người dùng ────────────────────────┐
│                                                                    │
│  Trình duyệt                        Flask (Python)                 │
│  ┌──────────────────────┐  HTTP    ┌───────────────────────────┐   │
│  │ http://127.0.0.1:5000│ ───────▶ │ routes.py / manage.py     │   │
│  │  hiển thị HTML + CSS │ ◀─────── │   │ gọi                   │   │
│  │  chạy JavaScript     │  HTML    │   ▼                       │   │
│  └──────────────────────┘          │ srs.py, quiz.py (logic)   │   │
│                                    │ models.py (SQLAlchemy) ───┼──▶ SQLite (.db)
│                                    │ templates/*.html (Jinja2) │   │
│                                    └───────────────────────────┘   │
└────────────────────────────────────────────────────────────────────┘
```

- **Flask** là web framework: nhận *request* (yêu cầu) từ trình duyệt, chạy hàm Python tương ứng, trả về *response* (thường là HTML).
- **Jinja2** là template engine: trộn dữ liệu Python vào file HTML.
- **SQLAlchemy** là ORM: thao tác database bằng class/đối tượng Python thay vì viết SQL thủ công.
- **Trình duyệt** (Chrome, Safari, Edge...) là giao diện: người dùng chạy server bằng lệnh `english-study` rồi mở `http://127.0.0.1:5000`.

Đây là kiến trúc **server-side rendering** (render HTML ở server): mỗi lần bấm nút/gửi form, trình duyệt gửi
request, Flask trả về trang HTML mới. JavaScript chỉ dùng thêm cho trải nghiệm (lật thẻ, phím tắt).

## 2. Vòng đời một request (ví dụ: bấm "Nhớ" khi ôn thẻ)

1. Trình duyệt gửi `POST /cards/5/review` với dữ liệu form `grade=4`.
2. Flask tìm hàm được gắn với URL đó: `review(card_id=5)` trong `routes.py`.
3. Hàm đọc thẻ từ DB, gọi `srs.review(...)` để tính lịch ôn mới, lưu DB.
4. Hàm trả về **redirect** sang `GET /decks/1/study`.
5. Trình duyệt tự gửi request GET đó, Flask render `study.html` với thẻ tiếp theo.

## 3. Cấu trúc thư mục cuối cùng

```
english-study/
├── pyproject.toml            # khai báo dự án, thư viện, công cụ
├── src/english_study/
│   ├── __init__.py           # create_app(): lắp ráp ứng dụng
│   ├── config.py             # đường dẫn file database theo hệ điều hành
│   ├── models.py             # bảng Deck, Card
│   ├── srs.py                # thuật toán SM-2 (Python thuần)
│   ├── quiz.py               # sinh câu hỏi trắc nghiệm (Python thuần)
│   ├── seed.py               # nạp dữ liệu mẫu từ CSV
│   ├── routes.py             # trang chủ, ôn thẻ, quiz
│   ├── manage.py             # CRUD bộ thẻ/thẻ + kiểm tra dữ liệu
│   ├── server.py             # điểm khởi chạy server web
│   ├── data/sample_words.csv
│   ├── templates/*.html
│   └── static/style.css
└── tests/                    # pytest
```

## 4. Nguyên tắc thiết kế đáng nói khi thuyết trình

1. **Tách logic thuần khỏi framework.** `srs.py` và `quiz.py` không import Flask hay DB, nên test rất dễ và có thể dùng lại ở nơi khác.
2. **App factory** (`create_app`): tạo app bằng hàm, cho phép tạo app riêng cho test với DB trong RAM.
3. **Blueprint**: chia route thành nhóm (`main` để học, `manage` để quản lý).
4. **Server kiểm tra dữ liệu** (validate) chứ không tin trình duyệt.
5. **Post/Redirect/Get**: sau khi POST thành công luôn redirect, tránh gửi form lại khi nhấn F5.

## 💬 Câu hỏi tự kiểm tra

- Flask, Jinja2, SQLAlchemy mỗi cái giữ vai trò gì?
- Server và trình duyệt trong app này đều chạy trên cùng một máy: ai gửi request, ai trả response?
- Điều gì xảy ra từ lúc bấm nút đến lúc thấy trang mới?
