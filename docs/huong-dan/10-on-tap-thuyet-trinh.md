# Phần 10: Ôn tập và chuẩn bị thuyết trình

## 1. Tóm tắt kiến thức theo tầng

| Tầng | File | Kỹ thuật/kiến thức |
|------|------|--------------------|
| Cấu hình dự án | `pyproject.toml`, `uv.lock` | uv, PEP 621, src layout, lock file, entry point script |
| Khởi tạo app | `__init__.py` | App factory, Blueprint, app context, cấu hình ghi đè cho test |
| Dữ liệu | `config.py`, `models.py`, `seed.py` | SQLite, SQLAlchemy ORM, quan hệ 1-n, cascade, `lazy="dynamic"`, index, UTC, platformdirs, CSV, `importlib.resources`, `PRAGMA user_version` |
| Nghiệp vụ | `srs.py`, `quiz.py` | Thuật toán SM-2, `IntEnum`, `dataclass(frozen)`, hàm thuần, tiêm phụ thuộc (`now`, `rng`) |
| Điều khiển | `routes.py`, `manage.py` | Route GET/POST, converter `<int:>`, validate server, PRG, flash, mã HTTP 400/404/422, `get_or_404`, custom filter |
| Giao diện | `templates/`, `static/` | Jinja2 kế thừa, macro, auto-escape; CSS variables, dark mode, responsive, lật thẻ 3D; JS phím tắt, event delegation, accessibility (ARIA) |
| Kiểm thử | `tests/` | pytest, fixture, test client, DB in-memory, ruff |
| Khởi chạy | `server.py` | argparse, server phát triển của Flask, debug mode |

## 2. Gợi ý dàn ý thuyết trình (10–15 phút)

1. **Vấn đề** (1'): học từ vựng hay quên; ôn đều mọi từ thì lãng phí thời gian.
2. **Giải pháp** (2'): flashcard + lặp lại ngắt quãng + quiz. **Demo nhanh**: thêm thẻ → ôn → quiz.
3. **Kiến trúc** (2'): sơ đồ ở phần 00; vì sao chọn Flask + SQLite, app chạy trên máy và mở bằng trình duyệt.
4. **Thuật toán SM-2** (3'): giải thích công thức, ví dụ 1 → 6 → 15 → 38 ngày; nút hiển thị trước "ôn lại sau...".
5. **Kỹ thuật đáng chú ý** (3'): chọn 2–3 điểm, ví dụ
   - tách logic thuần → test dễ;
   - validate + PRG + giữ dữ liệu khi lỗi;
   - `PRAGMA user_version` để seed một lần;
   - bẫy `disabled` input trong quiz.
6. **Kiểm thử** (1'): chạy `uv run pytest` trực tiếp trước lớp: 29 test xanh trong < 1 giây.
7. **Hạn chế & hướng phát triển** (1'): xem mục 4.

> Mẹo demo: chuẩn bị DB riêng cho buổi thuyết trình bằng `ENGLISH_STUDY_DB=~/demo.db uv run english-study`,
> để không lẫn dữ liệu cá nhân và dễ làm lại từ đầu.

## 3. Câu hỏi thầy/lớp có thể hỏi và gợi ý trả lời

**Vì sao chọn Flask mà không phải Django?**
App nhỏ, một người dùng, không cần hệ thống admin/auth có sẵn của Django. Flask gọn, tự chọn thành phần (SQLAlchemy, Jinja), dễ hiểu từng phần.

**Vì sao làm ứng dụng web?**
Giao diện HTML/CSS chạy trên mọi hệ điều hành có trình duyệt, không phải viết riêng cho từng nền tảng. Công cụ dev của trình duyệt (F12) giúp debug giao diện dễ dàng.

**Đưa app lên Internet cho nhiều người dùng được không?**
Chưa, cần thêm: server WSGI thật (gunicorn/waitress) thay cho `app.run()`; đăng nhập và mỗi người một dữ liệu riêng (thêm cột `user_id`); CSRF token; `SECRET_KEY` bí mật; có thể chuyển SQLite sang PostgreSQL khi nhiều người ghi cùng lúc.

**SQL injection thì sao?**
Mọi truy vấn qua SQLAlchemy dùng tham số ràng buộc (bound parameters), dữ liệu người dùng không bao giờ được ghép thẳng vào chuỗi SQL. Câu duy nhất ghép chuỗi là `PRAGMA user_version = {SEEDED_VERSION}`, giá trị là hằng số trong code.

**XSS thì sao?**
Jinja2 tự escape `{{ }}`, nên người dùng nhập `<script>` vào nghĩa của từ sẽ chỉ hiển thị dưới dạng chữ.

**CSRF?**
App chỉ lắng nghe `127.0.0.1` và dùng cho một người trên máy cá nhân nên rủi ro thấp. Nếu đưa lên mạng cần thêm CSRF token (Flask-WTF) và `SECRET_KEY` bí mật. Đây là một **hạn chế đã biết**, nói thẳng sẽ được đánh giá cao.

**SM-2 có nhược điểm gì?**
Mức nhớ do người dùng tự chấm (chủ quan); thẻ quên nhiều bị `ease` thấp mãi ("ease hell"). Thuật toán mới hơn như FSRS (Anki dùng) mô hình hoá trí nhớ chính xác hơn. Nhờ tách `srs.py`, có thể thay thuật toán mà không sửa route.

**Nếu thêm cột mới vào bảng thì sao?**
`db.create_all()` không sửa bảng đã có. Cần migration (Flask-Migrate/Alembic) để nâng cấp DB của người dùng mà không mất dữ liệu.

**Vì sao lưu thời gian UTC?**
Tránh lỗi khi đổi múi giờ/giờ mùa hè; so sánh `due <= now` luôn nhất quán.

**Làm sao biết code đúng?**
29 test tự động: unit test cho thuật toán, integration test cho route với DB in-memory. Chạy dưới 1 giây.

## 4. Hạn chế và hướng phát triển (để nói ở cuối)

- Import CSV và dán nhiều thẻ một lúc từ giao diện (hàm `import_csv` đã có sẵn).
- Phát âm bằng Web Speech API (`speechSynthesis.speak`).
- Thống kê tiến độ, chuỗi ngày học liên tiếp.
- Migration DB khi schema thay đổi.
- Đưa lên Internet: tài khoản người dùng, CSRF token, server WSGI (gunicorn), PostgreSQL.

## 5. Bài tập mở rộng tự làm (để hiểu sâu hơn)

Làm được 1–2 bài này trước buổi thuyết trình sẽ chứng tỏ bạn thực sự hiểu code:

1. **Dễ:** thêm số thẻ "đã thuộc" (`interval_days >= 21`) vào trang chủ.
2. **Vừa:** nút 🔊 trên flashcard đọc từ tiếng Anh bằng `speechSynthesis` (chỉ cần JS trong `study.html`).
3. **Vừa:** quiz chiều ngược lại (cho nghĩa, chọn từ). Gợi ý: thêm tham số cho `build_quiz`, viết test trước.
4. **Khó:** trang import CSV: form `<input type="file">`, route POST dùng `request.files`, gọi `import_csv`, kèm test.

## 6. Checklist trước khi thuyết trình

- [ ] `uv sync` trên máy sạch chạy được
- [ ] `uv run pytest` xanh, `uv run ruff check .` sạch
- [ ] `uv run english-study` mở được trang trong trình duyệt
- [ ] Demo được: tạo bộ → thêm thẻ (có lỗi validate) → ôn (phím tắt) → quiz → kết quả
- [ ] Giải thích được công thức SM-2 bằng lời + ví dụ số
- [ ] Trả lời được các câu ở mục 3 mà không cần nhìn
- [ ] `git log` thể hiện quá trình xây dựng từng phần
