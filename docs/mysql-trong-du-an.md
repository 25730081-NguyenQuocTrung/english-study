# MySQL trong English Study

Tài liệu này giải thích app dùng MySQL ở đâu, dữ liệu đi qua những tầng nào và vì sao thiết kế như vậy.

> **Trạng thái:** tài liệu mô tả app **sau khi hoàn thành phần 11**. Trước đó code trên `main` chỉ dùng SQLite.
> Khái niệm nền: [mysql-tong-quan.md](mysql-tong-quan.md). Các bước thực hiện: [huong-dan/11-mysql-phan-cong.md](huong-dan/11-mysql-phan-cong.md).

## 1. Bức tranh chung

App hỗ trợ **hai** database và chọn bằng biến môi trường lúc khởi động:

```
Trình duyệt ──HTTP──▶ Flask (routes.py, manage.py)
                          │  đối tượng Python: Deck, Card
                          ▼
                      SQLAlchemy ORM (models.py)
                          │
            DATABASE_URL có được đặt không? (config.py)
                ┌─────────┴──────────┐
             không                   có
                ▼                    ▼
          file SQLite          PyMySQL ──cổng 3306──▶ MySQL server
```

| Lệnh | Database |
|---|---|
| `uv run english-study` | SQLite |
| `uv run --env-file .env english-study` | MySQL |

Hai database độc lập, không tự đồng bộ với nhau.

## 2. Vì sao hỗ trợ cả hai?

- **SQLite làm mặc định**: ai tải về cũng chạy được ngay, test nhanh, không cần cài server.
- **MySQL khi cần**: dùng một database server thật, và là bước chuẩn bị nếu sau này đưa app lên mạng.
- **Chi phí thấp**: route, quiz và thuật toán SM-2 không phải sửa, vì chúng chỉ làm việc với ORM hoặc không đụng tới database.

## 3. Vai trò từng file

| File | Vai trò với MySQL |
|---|---|
| `config.py` | Đọc `DATABASE_URL`, không có thì trả về đường dẫn SQLite |
| `__init__.py` | Khởi tạo kết nối, bật `pool_pre_ping`, gọi `create_all()` để tạo bảng |
| `models.py` | Định nghĩa bảng, kiểu cột và collation |
| `seed.py` | Tạo bộ mẫu một lần, ghi dấu vào `app_meta` |
| `copy_data.py` | Chép dữ liệu từ SQLite sang (chạy tay, một lần) |
| `routes.py`, `manage.py` | Không đổi |
| `srs.py`, `quiz.py` | Không đổi, không biết database tồn tại |
| `.env` | Địa chỉ và mật khẩu của từng máy, không commit |

## 4. Các bảng

```
deck                     card                          app_meta
─────────────────        ───────────────────────       ──────────────────
id          PK           id             PK             name   PK
name        UNIQUE  ◀──  deck_id        FK, index      value
description              word, meaning
                         phonetic, example
                         ease           DOUBLE
                         interval_days
                         repetitions
                         due            DATETIME(6), index
```

Lệnh tạo bảng `card` mà SQLAlchemy sinh ra cho MySQL (index được tạo bằng lệnh riêng):

```sql
CREATE TABLE card (
    id INTEGER NOT NULL AUTO_INCREMENT,
    deck_id INTEGER NOT NULL,
    word VARCHAR(200) NOT NULL,
    meaning VARCHAR(500) NOT NULL,
    phonetic VARCHAR(200),
    example TEXT,
    ease DOUBLE NOT NULL,
    interval_days INTEGER NOT NULL,
    repetitions INTEGER NOT NULL,
    due DATETIME(6) NOT NULL,
    PRIMARY KEY (id),
    FOREIGN KEY(deck_id) REFERENCES deck (id)
)ENGINE=InnoDB CHARSET=utf8mb4 COLLATE utf8mb4_0900_as_ci
```

`app_meta` thay cho `PRAGMA user_version` của SQLite. Hiện nó chỉ có một dòng `sample_deck_seeded = 1`, nghĩa là bộ mẫu đã được tạo, đừng tạo lại.

## 5. Bốn quyết định thiết kế

| Quyết định | Lý do |
|---|---|
| Collation `utf8mb4_0900_as_ci` | Tiếng Việt cần phân biệt dấu: "Má" và "Mã" là hai tên khác nhau. Vẫn không phân biệt hoa thường, khớp với cách app kiểm tra trùng |
| `DATETIME(6)` cho `due` | `DATETIME` thường làm tròn đến giây, thẻ vừa tạo có thể bị đẩy sang tương lai và chưa hiện ra để ôn |
| `DOUBLE` cho `ease` | Hệ số SM-2 được cộng dồn qua nhiều lần ôn, `FLOAT` 4 byte làm nó lệch dần |
| Lưu giờ **UTC** | `DATETIME` không lưu múi giờ. App tự tính giờ bằng `utcnow()`, không dùng `NOW()` của MySQL, nên không phụ thuộc múi giờ của server |

## 6. Ví dụ: bấm "Nhớ" khi ôn một thẻ

1. Trình duyệt gửi `POST /cards/5/review` với `grade`.
2. `routes.review()` gọi `db.get_or_404(Card, 5)`. SQLAlchemy lấy một kết nối và gửi:

   ```sql
   SELECT ... FROM card WHERE card.id = 5
   ```

3. `srs.review()` tính `ease`, `interval_days`, `repetitions`, `due` mới bằng Python thuần.
4. Gán giá trị mới vào đối tượng `card`, rồi `db.session.commit()`:

   ```sql
   UPDATE card SET ease=..., interval_days=..., repetitions=..., due=... WHERE card.id = 5;
   COMMIT;
   ```

   SQLAlchemy chỉ đưa vào `UPDATE` những cột có thay đổi.
5. App chuyển hướng về trang ôn, truy vấn thẻ đến hạn tiếp theo.

Với SQLite, các bước trên y hệt; chỉ khác nơi nhận câu SQL.

## 7. An toàn

- **Chống SQL injection**: giá trị người dùng nhập được gửi dưới dạng tham số, không ghép vào chuỗi SQL. Bỏ `PRAGMA` cũng bỏ luôn câu SQL ghép chuỗi duy nhất của app.
- **Mật khẩu** nằm trong `.env`, đã được `.gitignore`.
- **User riêng**: app không dùng `root`.
- **Test không chạm dữ liệu thật**: tên database test phải kết thúc bằng `_test`.

## 8. Giới hạn hiện tại

- **Chưa có đăng nhập và `user_id`**: nhiều người cùng dùng một database sẽ thấy và sửa chung bộ thẻ, chung cả tiến độ ôn. MySQL không tự giải quyết việc này.
- **Chưa có migration**: `create_all()` chỉ tạo bảng còn thiếu. Muốn đổi cột của bảng đã có dữ liệu thì cần công cụ như Flask-Migrate.
- **Kiểm tra trùng từ trong một bộ** chỉ làm ở code Python, database chưa có ràng buộc `UNIQUE (deck_id, word)`.
- **Trang chủ** gửi 3 câu đếm cho mỗi bộ thẻ. Với vài chục bộ thì không đáng kể; nhiều hơn thì nên gộp bằng `GROUP BY`.

## 9. Câu hỏi có thể gặp khi thuyết trình

**Vì sao đổi database mà gần như không sửa code?**
Vì app làm việc với ORM. SQLAlchemy dịch cùng một đoạn Python thành SQL phù hợp với từng database.

**Vậy ORM giải quyết hết khác biệt?**
Không. Nhóm phải tự xử lý lệnh `PRAGMA`, độ chính xác của thời gian và số thực, và collation.

**Làm sao biết app chạy đúng trên MySQL?**
Cùng một bộ test chạy trên cả SQLite và MySQL, cộng với bảng kiểm tra tay ở phần 11e.

**App này có thật sự cần MySQL không?**
Với một người dùng trên máy cá nhân thì không, SQLite là đủ. MySQL có ích khi app chạy trên server cho nhiều người, và khi đó còn phải thêm đăng nhập.
