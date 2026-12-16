# Hướng dẫn xây dựng lại "English Study" từ đầu

Bộ hướng dẫn này giúp bạn **tự gõ lại** toàn bộ ứng dụng English Study trong một repo mới, từng bước một,
để hiểu rõ mỗi dòng code làm gì và vì sao viết như vậy.

## Ứng dụng làm được gì?

- Quản lý **bộ thẻ** (deck) và **thẻ từ vựng** (card): tạo, sửa, xoá, kiểm tra dữ liệu nhập.
- **Ôn flashcard** theo thuật toán lặp lại ngắt quãng **SM-2**: thẻ nào sắp quên thì được nhắc ôn.
- **Quiz trắc nghiệm** 4 đáp án, chấm điểm và xem lại đáp án.
- Chạy như **ứng dụng web** trên máy (mở bằng trình duyệt), dữ liệu lưu trong **SQLite**.

## Lộ trình

| Phần | Nội dung | Kiến thức chính |
|------|----------|-----------------|
| [00](00-tong-quan.md) | Tổng quan kiến trúc | Mô hình request/response, cấu trúc thư mục |
| [01](01-khoi-tao-du-an.md) | Khởi tạo dự án | uv, `pyproject.toml`, src layout, git |
| [02](02-flask-app-factory.md) | Flask app đầu tiên | App factory, Blueprint, route, debug mode |
| [03a](03a-model-deck.md) | Cơ sở dữ liệu, model Deck | SQLite, SQLAlchemy ORM, session, platformdirs |
| [03b](03b-model-card.md) | Model Card, quan hệ Deck ↔ Card | Khoá ngoại, quan hệ 1-n, `relationship`, `lazy="dynamic"` |
| [04](04-thuat-toan-srs.md) | Thuật toán SM-2 | dataclass, Enum, hàm thuần, viết test với pytest |
| [05](05-giao-dien-trang-chu.md) | Giao diện nền & trang chủ | Jinja2 kế thừa template, static file, seed dữ liệu CSV |
| [06](06-quan-ly-bo-the.md) | Quản lý bộ thẻ & thẻ (CRUD) | Form POST, validate, PRG, flash, macro Jinja |
| [07](07-on-flashcard.md) | Ôn flashcard | Ghép SRS với DB, custom filter, JS bàn phím, CSS lật thẻ 3D |
| [08](08-quiz.md) | Quiz trắc nghiệm | Sinh câu hỏi ngẫu nhiên, form nhiều câu, JS từng câu một |
| [09](09-kiem-thu.md) | Kiểm thử & chất lượng code | pytest fixture, test client, DB in-memory, ruff |
| [10](10-on-tap-thuyet-trinh.md) | Ôn tập & chuẩn bị thuyết trình | Tóm tắt kiến thức, câu hỏi thầy hay hỏi |

## Cách dùng bộ hướng dẫn

1. Làm **theo thứ tự**: phần sau dựa trên code của phần trước.
2. Mỗi bước mở đầu bằng khung **Là gì? / Vì sao cần?**: đọc kỹ khung này trước khi gõ code, để biết mình đang làm gì và tại sao.
3. **Tự gõ code**, đừng copy-paste cả khối. Gõ chậm giúp bạn để ý từng chi tiết.
4. Cuối mỗi phần có mục **✅ Kiểm tra** (chạy thử để chắc chắn đúng) và **🧠 Ghi nhớ** (kiến thức cần nắm để thuyết trình).
5. Mục **💬 Câu hỏi tự kiểm tra**: tự trả lời thành lời trước khi sang phần mới. Nếu không trả lời được, đọc lại phần đó.
6. Khi bí, so sánh với repo gốc: `src/english_study/...`.

> Mẹo: commit git sau mỗi phần (`git commit -m "Phần 03a: model Deck"`). Khi thuyết trình bạn có thể mở
> `git log` để kể lại quá trình xây dựng từng bước.
