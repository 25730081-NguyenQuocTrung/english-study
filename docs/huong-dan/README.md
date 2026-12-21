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
| [04b](04b-khung-song-song.md) | Khung chung để làm song song | Jinja2 kế thừa template, static file, stub route, chia quyền sở hữu file |
| [05](05-giao-dien-trang-chu.md) | Dữ liệu mẫu & trang chủ | Seed dữ liệu CSV, `PRAGMA user_version`, trạng thái rỗng |
| [06](06-quan-ly-bo-the.md) | Quản lý bộ thẻ & thẻ (CRUD) | Form POST, validate, PRG, flash, macro Jinja |
| [07](07-on-flashcard.md) | Ôn flashcard | Ghép SRS với DB, custom filter, JS bàn phím, CSS lật thẻ 3D |
| [08](08-quiz.md) | Quiz trắc nghiệm | Sinh câu hỏi ngẫu nhiên, form nhiều câu, JS từng câu một |
| [08b](08b-tich-hop.md) | Tích hợp phần 05–08 | git merge, gỡ conflict, dọn stub, kiểm tra luồng xuyên phần |
| [09](09-kiem-thu.md) | Kiểm thử & chất lượng code | pytest fixture, test client, DB in-memory, ruff |
| [10](10-on-tap-thuyet-trinh.md) | Ôn tập & chuẩn bị thuyết trình | Tóm tắt kiến thức, câu hỏi thầy hay hỏi |
| [11](11-mysql-phan-cong.md) | Chuyển sang MySQL: cài đặt và phân công (tuỳ chọn) | Client – server, user và quyền, biến môi trường |
| [11a](11a-mysql-ket-noi.md) | MySQL: kết nối (TV1) | URL kết nối, connection pool |
| [11b](11b-mysql-model-seed.md) | MySQL: model và seed (TV2) | Collation, `DATETIME(6)`, thay `PRAGMA user_version` của phần 05 |
| [11c](11c-mysql-chuyen-du-lieu.md) | MySQL: chuyển dữ liệu (TV3) | Engine, transaction, khoá ngoại |
| [11d](11d-mysql-kiem-thu.md) | MySQL: kiểm thử (TV4) | Một bộ test cho hai database |
| [11e](11e-mysql-tich-hop.md) | MySQL: tích hợp (cả nhóm) | Gộp nhánh, chép dữ liệu, sao lưu |

## Làm song song theo nhóm

Phần 05, 06, 07, 08 làm **cùng lúc** được, mỗi thành viên một nhánh:

```
01 → 02 → 03a → 03b → 04 → 04b ─┬─ 05 Trang chủ ───┐
                                ├─ 06 Quản lý ─────┤
                                ├─ 07 Ôn thẻ ──────┼─→ 08b Tích hợp → 09 → 10
                                └─ 08 Quiz ────────┘
```

- **04b** (1 người): dựng layout, CSS và **stub** cho mọi route, để link giữa các phần chạy được trước khi phần đó xong.
  Phần này cũng có **bảng sở hữu file**: ai được sửa file nào. Giữ đúng bảng thì khi gộp không bị conflict.
- **05–08**: mỗi người thay stub của mình bằng code thật trên nhánh riêng, tự kiểm tra bằng "dữ liệu thử" của 04b.
- **08b**: gộp 4 nhánh, xoá khung tạm, kiểm tra các luồng đi qua nhiều phần.

Làm một mình thì cứ đi lần lượt 04b → 05 → 06 → 07 → 08 → 08b.

## Cách dùng bộ hướng dẫn

1. Làm **theo thứ tự** của sơ đồ trên: phần sau dựa trên code của phần trước (riêng 05–08 không phụ thuộc nhau).
2. Mỗi bước mở đầu bằng khung **Là gì? / Vì sao cần?**: đọc kỹ khung này trước khi gõ code, để biết mình đang làm gì và tại sao.
3. **Tự gõ code**, đừng copy-paste cả khối. Gõ chậm giúp bạn để ý từng chi tiết.
4. Cuối mỗi phần có mục **✅ Kiểm tra** (chạy thử để chắc chắn đúng) và **🧠 Ghi nhớ** (kiến thức cần nắm để thuyết trình).
5. Mục **💬 Câu hỏi tự kiểm tra**: tự trả lời thành lời trước khi sang phần mới. Nếu không trả lời được, đọc lại phần đó.
6. Khi bí, so sánh với repo gốc: `src/english_study/...`.

> Mẹo: commit git sau mỗi phần (`git commit -m "Phần 03a: model Deck"`). Khi thuyết trình bạn có thể mở
> `git log` để kể lại quá trình xây dựng từng bước.
