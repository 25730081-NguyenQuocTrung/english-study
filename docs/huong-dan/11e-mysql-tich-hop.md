# Phần 11e: Tích hợp và chạy thật trên MySQL (cả nhóm)

**Mục tiêu:** gộp 4 nhánh, chạy toàn bộ test trên MySQL, chép dữ liệu cũ và kiểm tra app bằng tay.

> **Người làm:** TV1 gộp nhánh, cả nhóm cùng kiểm tra.
> **Điều kiện:** 4 nhánh 11a–11d đã đẩy lên GitHub.

## Bước 1: Gộp 4 nhánh

```bash
git switch main && git pull
git merge origin/phan-11a-ket-noi
git merge origin/phan-11b-model-seed
git merge origin/phan-11c-chuyen-du-lieu
git merge origin/phan-11d-kiem-thu
uv sync
```

Không nhánh nào sửa chung file nên **không được có conflict**. Nếu có, ai đó đã sửa ngoài [bảng sở hữu file](11-mysql-phan-cong.md#bảng-sở-hữu-file). Cách gỡ xem phần 08b.

## Bước 2: Chạy test trên hai database

```bash
uv run ruff check .
uv run pytest                      # SQLite
uv run --env-file .env pytest      # MySQL
```

Cả hai phải xanh hết. Còn test đỏ trên MySQL thì **chưa làm bước 3**.

| Test đỏ | Người xem |
|---|---|
| `test_config.py`, lỗi kết nối | TV1 |
| `test_database.py`, `..._seeded_only_once` | TV2 |
| `test_copy_data.py` | TV3 |
| Test bị treo, lỗi trong fixture `app` | TV4 |

## Bước 3: Chép dữ liệu cũ (nếu muốn giữ)

> **Phải làm trước khi mở app với MySQL lần đầu.** Mở app trước thì bộ mẫu được tạo, database không còn trống và script sẽ từ chối chép.

```bash
uv run --env-file .env python -m english_study.copy_data
```

Lỡ mở app trước rồi thì tạo lại database bằng tài khoản `root`. Lệnh này **xoá hết dữ liệu trong MySQL**, file SQLite không bị ảnh hưởng:

```sql
DROP DATABASE english_study;
CREATE DATABASE english_study CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_as_ci;
```

Gặp lỗi khi chép: xem bảng cuối phần 11c.

## Bước 4: Chạy app và kiểm tra bằng tay

```bash
uv run --env-file .env english-study --debug
```

| # | Thao tác | Mong đợi | Phần |
|---|---|---|---|
| 1 | Mở trang chủ | Đủ bộ thẻ và tiến độ như bản SQLite (hoặc bộ mẫu nếu không chép) | 11a, 11c |
| 2 | Tạo hai bộ "Má" và "Mã" | Tạo được cả hai | 11b |
| 3 | Tạo bộ "má" | Báo trùng tên | 11b |
| 4 | Thêm thẻ có phiên âm `/əˈbæn.dən/` | Hiển thị đúng, không có dấu `?` | 11a, 11b |
| 5 | Ôn một thẻ, bấm "Nhớ" | Số thẻ cần ôn giảm 1 | 11b |
| 6 | Xoá một bộ có thẻ | Xoá được, không lỗi khoá ngoại | 11b |
| 7 | Tắt app, chạy lại | Dữ liệu còn nguyên | 11a |
| 8 | Chạy `uv run english-study` (không có `.env`) | Dữ liệu SQLite cũ, không có bộ "Má" | 11a |

Nhìn dữ liệu trực tiếp trong MySQL:

```bash
mysql -u english_study -p english_study
```

```sql
SHOW TABLES;
SHOW CREATE TABLE card;
SELECT d.name, COUNT(c.id) AS so_the
FROM deck d LEFT JOIN card c ON c.deck_id = d.id
GROUP BY d.id, d.name;
```

## Bước 5: Cập nhật `README.md` và đẩy lên

Thêm vào mục "Dữ liệu" của `README.md` ở thư mục gốc:

````markdown
### Dùng MySQL (tuỳ chọn)

Cài MySQL và tạo database theo `docs/huong-dan/11-mysql-phan-cong.md`, chép `.env.example` thành `.env`, điền mật khẩu rồi chạy:

```bash
uv run --env-file .env english-study
```
````

```bash
git add README.md && git commit -m "Phần 11e: tích hợp MySQL" && git push
```

## Sao lưu

```bash
mysqldump -u english_study -p --no-tablespaces english_study > sao_luu.sql    # lưu
mysql -u english_study -p english_study < sao_luu.sql                         # khôi phục
```

`--no-tablespaces` để không cần quyền `PROCESS`, thứ mà user của app không có. Trên Windows, chạy hai lệnh này trong **Command Prompt** thay vì PowerShell, và đừng commit file sao lưu.

## 🧠 Ghi nhớ

- Thứ tự an toàn: gộp → test → chép dữ liệu → mở app.
- Bỏ `--env-file .env` là quay về SQLite ngay, nên luôn có đường lui.
- Hai database **độc lập**: thêm thẻ khi chạy MySQL sẽ không xuất hiện trong SQLite.

## 💬 Câu hỏi tự kiểm tra

- Vì sao phải chép dữ liệu trước khi mở app lần đầu?
- Làm sao biết app đang chạy với database nào?
- Nếu nhóm muốn dùng chung dữ liệu, chỉ đổi `DATABASE_URL` đã đủ chưa? (Xem mục "Giới hạn" trong [MySQL trong dự án](../mysql-trong-du-an.md).)
