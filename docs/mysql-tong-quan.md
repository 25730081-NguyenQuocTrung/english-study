# MySQL: tổng quan

Tài liệu này giải thích MySQL là gì và các khái niệm cần biết để hiểu phần MySQL của English Study.
Ví dụ đều lấy từ hai bảng `deck` (bộ thẻ) và `card` (thẻ) của app.

> Cách MySQL được dùng trong app: [mysql-trong-du-an.md](mysql-trong-du-an.md).
> Cách cài đặt và tích hợp: [huong-dan/11-mysql-phan-cong.md](huong-dan/11-mysql-phan-cong.md).

## 1. MySQL là gì?

MySQL là một **hệ quản trị cơ sở dữ liệu quan hệ** (RDBMS) mã nguồn mở:

- **Cơ sở dữ liệu**: nơi lưu dữ liệu lâu dài, tắt app vẫn còn.
- **Quan hệ**: dữ liệu nằm trong các **bảng**, bảng này trỏ tới bảng kia.
- **Hệ quản trị**: một chương trình lo việc lưu, tìm, bảo vệ dữ liệu và phục vụ nhiều người cùng lúc.

Ta ra lệnh cho MySQL bằng ngôn ngữ **SQL**.

## 2. Mô hình client – server

```
┌──────────────┐   SQL qua cổng 3306   ┌──────────────┐      ┌──────────┐
│ Client       │ ────────────────────▶ │ MySQL server │ ───▶ │ Ổ đĩa    │
│ (app Flask,  │ ◀──────────────────── │ (mysqld)     │ ◀─── │          │
│  lệnh mysql) │        kết quả        └──────────────┘      └──────────┘
└──────────────┘
```

Server chạy nền và là chương trình duy nhất chạm vào file dữ liệu. Client phải **kết nối và đăng nhập**. Client và server có thể ở hai máy khác nhau.

Đây là khác biệt lớn nhất so với SQLite. SQLite chỉ là một thư viện nằm trong app, đọc ghi thẳng vào một file.

## 3. So sánh với SQLite

| | SQLite | MySQL |
|---|---|---|
| Cách chạy | Thư viện trong app | Server riêng |
| Cài đặt | Không cần | Phải cài, tạo user và database |
| Lưu ở đâu | Một file `.db` | Thư mục do server quản lý |
| Đăng nhập, phân quyền | Không có | Có |
| Nhiều người ghi cùng lúc | Mỗi lúc một người ghi | Nhiều người, khoá theo dòng |
| Kiểm tra kiểu và độ dài | Dễ dãi | Chặt |
| Khoá ngoại | Phải bật mới kiểm tra | Luôn kiểm tra (InnoDB) |
| Hợp với | App cá nhân, thử nghiệm | Web nhiều người dùng |

Không cái nào "tốt hơn" tuyệt đối. App một người dùng trên máy cá nhân thì SQLite gọn hơn; nhiều người dùng chung một server thì MySQL phù hợp hơn.

## 4. Các khái niệm chính

### Bảng, khoá chính, khoá ngoại

```
deck                          card
┌────┬────────────────┐       ┌────┬─────────┬─────────┐
│ id │ name           │       │ id │ deck_id │ word    │
├────┼────────────────┤       ├────┼─────────┼─────────┤
│ 1  │ Từ vựng cơ bản │ ◀──┬──│ 1  │ 1       │ abandon │
│ 2  │ IELTS Writing  │    └──│ 2  │ 1       │ achieve │
└────┴────────────────┘       └────┴─────────┴─────────┘
```

- **Khoá chính** (primary key): `id`, định danh duy nhất mỗi dòng. `AUTO_INCREMENT` để MySQL tự cấp số.
- **Khoá ngoại** (foreign key): `card.deck_id` trỏ tới `deck.id`. MySQL từ chối thẻ trỏ tới bộ không tồn tại.
- **UNIQUE**: `deck.name` không được trùng.

### Index

**Index** giống mục lục sách: tìm theo cột có index thì không phải đọc hết bảng. Đổi lại, mỗi lần ghi phải cập nhật thêm index. App đặt index cho `card.deck_id` và `card.due`, hai cột hay dùng để lọc.

### Transaction

**Transaction** gom nhiều lệnh thành một khối: thành công hết (`COMMIT`) hoặc huỷ hết (`ROLLBACK`). Ví dụ xoá bộ thẻ gồm hai việc, xoá thẻ và xoá bộ. Mất điện giữa chừng cũng không để lại trạng thái xoá dở.

Bốn tính chất của transaction gọi tắt là **ACID**: nguyên tử (Atomicity), nhất quán (Consistency), cô lập (Isolation), bền vững (Durability).

### InnoDB

**Storage engine** là phần của MySQL lo việc lưu dữ liệu xuống đĩa. **InnoDB** là engine mặc định, hỗ trợ transaction, khoá ngoại và khoá theo dòng.

### Bảng mã và collation

- **Bảng mã** (charset) quyết định lưu được ký tự nào. `utf8mb4` lưu được mọi ký tự Unicode, gồm tiếng Việt, phiên âm và emoji. Tên `utf8` cũ của MySQL chỉ lưu tối đa 3 byte mỗi ký tự, nên thiếu emoji.
- **Collation** quyết định cách so sánh:

| Collation | "Má" = "Mã"? | "TEST" = "test"? |
|---|---|---|
| `utf8mb4_0900_ai_ci` (mặc định) | Có | Có |
| `utf8mb4_0900_as_ci` (dự án dùng) | **Không** | Có |
| `utf8mb4_bin` | Không | Không |

### User và quyền

Mỗi client đăng nhập bằng một user. Nên cấp quyền **vừa đủ**: app dùng user chỉ có quyền trên database của nó, `root` chỉ dùng để quản trị.

## 5. SQL cơ bản

```sql
-- Thêm
INSERT INTO deck (name, description) VALUES ('IELTS Writing', '');

-- Đọc: các thẻ đến hạn của bộ 1
SELECT word, meaning FROM card
WHERE deck_id = 1 AND due <= UTC_TIMESTAMP(6)
ORDER BY due;

-- Đếm số thẻ mỗi bộ
SELECT d.name, COUNT(c.id)
FROM deck d LEFT JOIN card c ON c.deck_id = d.id
GROUP BY d.id, d.name;

-- Sửa
UPDATE card SET meaning = 'đạt được' WHERE id = 2;

-- Xoá (quên WHERE là xoá hết bảng!)
DELETE FROM card WHERE id = 2;
```

Lệnh hữu ích khi xem database:

| Lệnh | Tác dụng |
|---|---|
| `SHOW DATABASES;` | Liệt kê database |
| `USE english_study;` | Chọn database |
| `SHOW TABLES;` | Liệt kê bảng |
| `DESCRIBE card;` | Xem các cột |
| `SHOW CREATE TABLE card;` | Xem đầy đủ lệnh tạo bảng |
| `EXPLAIN SELECT ...;` | Xem câu truy vấn có dùng index không |
| `EXIT;` | Thoát |

## 6. Phiên bản

- **MySQL 8.4** là bản **LTS** (hỗ trợ dài hạn), hợp để cả nhóm dùng thống nhất. Dự án chọn bản này.
- **MariaDB** tách ra từ MySQL và khá giống, nhưng không giống hoàn toàn. Nó không có collation `utf8mb4_0900_as_ci` mà dự án dùng.

## 7. Tóm tắt để thuyết trình

1. MySQL là server quản lý dữ liệu dạng bảng, app nói chuyện với nó bằng SQL qua mạng.
2. Khoá chính định danh dòng, khoá ngoại nối bảng, index giúp tìm nhanh.
3. Transaction bảo đảm "được cả hoặc không gì cả".
4. So với SQLite: cài đặt nhiều hơn, đổi lại phục vụ nhiều người, phân quyền và kiểm tra dữ liệu chặt hơn.
