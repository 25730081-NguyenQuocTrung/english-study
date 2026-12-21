# English Study

Ứng dụng web học tiếng Anh bằng **flashcard** (lặp lại ngắt quãng SM-2) và **quiz trắc nghiệm**.

Kiến trúc: Flask render giao diện HTML, mở bằng trình duyệt. Dữ liệu lưu trong SQLite trên máy (mặc định) hoặc MySQL.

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

## Dùng MySQL (tuỳ chọn)

Mặc định app dùng SQLite và không cần cài gì thêm. Làm phần này nếu bạn muốn chạy app với MySQL.
Cần làm xong mục [Cài đặt](#cài-đặt) (`uv sync`) trước. Mọi lệnh `uv` chạy ở **thư mục gốc của repo**.

| Bước | Việc cần làm |
|---|---|
| 1 | Cài MySQL 8.4: [macOS](#bước-1a-cài-mysql-trên-macos) hoặc [Windows](#bước-1b-cài-mysql-trên-windows) |
| 2 | Tạo database, user và file `.env`: [bằng script](#bước-2-cách-nhanh-dùng-script) **hoặc** [thủ công](#bước-2-cách-thủ-công) |
| 3 | [Kiểm tra và chạy app](#bước-3-kiểm-tra-và-chạy-app) |

Hãy dùng đúng **MySQL 8.4**. MariaDB không chạy được, vì không có collation `utf8mb4_0900_as_ci` mà app dùng.

### Bước 1a: Cài MySQL trên macOS

Cần [Homebrew](https://brew.sh). Mở **Terminal**:

1. Cài MySQL:

   ```bash
   brew install mysql@8.4
   ```

2. Thêm lệnh `mysql` vào `PATH` (Homebrew không tự làm việc này với bản `@8.4`):

   ```bash
   echo "export PATH=\"$(brew --prefix)/opt/mysql@8.4/bin:\$PATH\"" >> ~/.zshrc
   source ~/.zshrc
   ```

3. Bật MySQL. Từ giờ nó tự chạy mỗi khi bạn đăng nhập máy:

   ```bash
   brew services start mysql@8.4
   ```

4. Đợi vài giây rồi kiểm tra, phải thấy `8.4.x`:

   ```bash
   mysql -u root -e "SELECT VERSION();"
   ```

Lúc mới cài, `root` (tài khoản quản trị của MySQL) **chưa có mật khẩu**. Muốn đặt thì chạy `mysql_secure_installation`.

### Bước 1b: Cài MySQL trên Windows

1. Mở <https://dev.mysql.com/downloads/mysql/>, chọn phiên bản **8.4.x LTS**, hệ điều hành **Microsoft Windows**, rồi tải file **MSI Installer**.
   Trang có thể mời đăng nhập; bấm **No thanks, just start my download** để bỏ qua.
2. Chạy file vừa tải, chọn kiểu cài **Typical**. Cài xong, để **MySQL Configurator** tự mở.
3. Trong MySQL Configurator, giữ các giá trị mặc định và chú ý:
   - **Port**: `3306`.
   - **Root password**: đặt mật khẩu cho `root` và **ghi nhớ nó**, bước 2 sẽ cần.
   - **Windows Service**: bật, để MySQL tự chạy cùng Windows.
   - Bấm **Execute** và đợi mọi mục hoàn thành.
4. Thêm lệnh `mysql` vào `PATH`: mở Start Menu, tìm **Edit the system environment variables** → **Environment Variables** →
   chọn `Path` ở phần *User variables* → **Edit** → **New**, dán đường dẫn sau rồi bấm OK:

   ```
   C:\Program Files\MySQL\MySQL Server 8.4\bin
   ```

5. Mở cửa sổ **PowerShell mới** rồi kiểm tra. Nhập mật khẩu `root`, phải thấy `8.4.x`:

   ```powershell
   mysql -u root -p -e "SELECT VERSION();"
   ```

### Bước 2, cách nhanh: dùng script

```bash
uv run python -m english_study.setup_mysql
```

Script tạo 2 database, user `english_study` với mật khẩu ngẫu nhiên và file `.env`. Nếu `root` có mật khẩu, script sẽ hỏi.
Chạy lại nhiều lần không làm mất dữ liệu. Xong thì chuyển thẳng tới [bước 3](#bước-3-kiểm-tra-và-chạy-app).

### Bước 2, cách thủ công

Làm phần này **thay cho** script, nếu bạn muốn tự làm và hiểu từng bước.

**2.1. Đăng nhập MySQL bằng `root`**

```bash
mysql -u root        # macOS, root chưa có mật khẩu
mysql -u root -p     # Windows, hoặc khi root đã có mật khẩu
```

Dấu nhắc đổi thành `mysql>`. Các lệnh SQL ở 2.2–2.4 gõ tại đây, mỗi lệnh kết thúc bằng dấu `;` và phải trả về `Query OK`.

**2.2. Tạo hai database**

```sql
CREATE DATABASE english_study CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_as_ci;
CREATE DATABASE english_study_test CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_as_ci;
```

- `english_study` chứa dữ liệu của app. `english_study_test` chỉ dành cho test và **bị xoá sạch mỗi lần chạy test**.
- `utf8mb4` lưu được tiếng Việt, phiên âm và emoji. `as_ci` phân biệt dấu ("Má" khác "Mã") nhưng không phân biệt hoa thường.

**2.3. Tạo user cho app**

Thay `mat_khau_cua_ban` bằng mật khẩu của bạn. Nên chỉ dùng chữ và số, vì ký tự như `@ : / # %` phải mã hoá khi ghi vào `.env`.

```sql
CREATE USER 'english_study'@'localhost' IDENTIFIED BY 'mat_khau_cua_ban';
```

**2.4. Cấp quyền cho user, rồi thoát**

```sql
GRANT ALL PRIVILEGES ON english_study.* TO 'english_study'@'localhost';
GRANT ALL PRIVILEGES ON english_study_test.* TO 'english_study'@'localhost';
EXIT;
```

App dùng user riêng thay vì `root`, nên nếu lộ mật khẩu thì chỉ ảnh hưởng hai database này.

**2.5. Thử đăng nhập bằng user mới**

```bash
mysql -u english_study -p -e "SHOW DATABASES;"
```

Nhập mật khẩu ở 2.3. Phải thấy cả `english_study` và `english_study_test`.

**2.6. Tạo file `.env`**

```bash
cp .env.example .env                  # macOS
```

```powershell
Copy-Item .env.example .env           # Windows PowerShell
```

Mở `.env` bằng trình soạn thảo, thay `mat_khau_cua_ban` bằng mật khẩu ở 2.3 trên **cả hai dòng**:

```
DATABASE_URL=mysql+pymysql://english_study:mat_khau_cua_ban@127.0.0.1:3306/english_study?charset=utf8mb4
TEST_DATABASE_URL=mysql+pymysql://english_study:mat_khau_cua_ban@127.0.0.1:3306/english_study_test?charset=utf8mb4
```

File `.env` chứa mật khẩu và đã nằm trong `.gitignore`. **Đừng commit hay gửi nó cho người khác.**

### Bước 3: Kiểm tra và chạy app

**3.1. Chạy test trên MySQL**, tất cả phải `passed`:

```bash
uv run --env-file .env pytest
```

**3.2. Chép dữ liệu SQLite cũ sang MySQL.** Bỏ qua nếu bạn mới dùng app lần đầu. Phải làm **trước khi mở app với MySQL lần đầu**,
vì script chỉ chép vào database còn trống. File SQLite cũ không bị thay đổi.

```bash
uv run --env-file .env python -m english_study.copy_data
```

**3.3. Chạy app**, rồi mở <http://127.0.0.1:8000>:

```bash
uv run --env-file .env english-study --port 8000
```

Dùng cổng 8000 vì trên macOS cổng mặc định 5000 thường bị AirPlay Receiver chiếm. App tự tạo bảng ở lần chạy đầu.

**3.4. Xem dữ liệu trong MySQL** (không bắt buộc). Mật khẩu nằm trong `.env`, giữa `english_study:` và `@`:

```bash
mysql -u english_study -p english_study -e "SELECT id, name FROM deck;"
```

> **Nhớ `--env-file .env` trong mỗi lần chạy.** Thiếu nó, app và test dùng SQLite. Dữ liệu ở hai database độc lập với nhau.

### Lỗi thường gặp

| Thông báo | Cách xử lý |
|---|---|
| `mysql: command not found` / `'mysql' is not recognized` | Làm lại bước thêm `PATH`, rồi mở cửa sổ terminal mới |
| `Can't connect to ... MySQL server` | MySQL chưa chạy. macOS: `brew services start mysql@8.4`. Windows: mở **Services**, tìm **MySQL84**, bấm **Start** |
| `Access denied for user 'english_study'` | Mật khẩu trong `.env` không khớp. Chạy script ở bước 2 để đặt lại |
| `Access denied for user 'root'` | Sai mật khẩu `root`, hoặc thiếu `-p` |
| `Unknown database` | Chưa tạo database, làm lại bước 2 |
| `Unknown collation: 'utf8mb4_0900_as_ci'` | Đang dùng MariaDB hoặc MySQL cũ, hãy cài MySQL 8.4 |
| `Address already in use` | Đổi cổng, ví dụ `--port 8001` |
| "Bảng deck ở database đích đã có dữ liệu" | Đã chép rồi, hoặc đã mở app trước khi chép. Xem bước 3 của [phần 11e](docs/huong-dan/11e-mysql-tich-hop.md) |

Đọc thêm: [MySQL tổng quan](docs/mysql-tong-quan.md), [MySQL trong dự án](docs/mysql-trong-du-an.md).

## Cấu trúc

```
src/english_study/
  __init__.py      create_app(): khởi tạo Flask, DB, seed dữ liệu mẫu
  config.py        chọn SQLite (đường dẫn theo OS) hoặc MySQL (DATABASE_URL)
  models.py        Deck, Card (kèm trạng thái ôn tập)
  srs.py           thuật toán SM-2 (không phụ thuộc Flask, dễ test)
  quiz.py          sinh câu hỏi trắc nghiệm
  routes.py        các trang: danh sách bộ thẻ, học flashcard, quiz
  manage.py        tạo/sửa/xoá bộ thẻ và thẻ
  seed.py          import CSV, bộ thẻ mẫu
  setup_mysql.py   tạo database, user MySQL và file .env
  copy_data.py     chép dữ liệu từ SQLite sang MySQL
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
