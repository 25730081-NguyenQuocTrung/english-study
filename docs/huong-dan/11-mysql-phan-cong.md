# Phần 11: Chuyển sang MySQL: cài đặt và phân công

**Mục tiêu:** app chạy được với **MySQL**, nhưng vẫn giữ SQLite làm mặc định. 4 thành viên làm song song, mỗi người một nhánh, không ai sửa file của người khác.

> **Đọc trước:** [MySQL là gì](../mysql-tong-quan.md) và [MySQL trong dự án này](../mysql-trong-du-an.md).
> **Code hoàn chỉnh** của phần này đã có trong repo gốc. Tự gõ lại trong repo của nhóm, khi bí thì so sánh.
> **Điều kiện:** đã xong phần 01–09, `uv run pytest` đang xanh trên `main`.

## Lộ trình

```
Bước 1 (mỗi người)   Bước 2 (TV1)       Bước 3 (song song)             Cả nhóm
Cài MySQL ─────────→ Khung chung ─┬─ 11a Kết nối ─────────── TV1 ─┐
                                  ├─ 11b Model & seed ────── TV2 ─┤
                                  ├─ 11c Chuyển dữ liệu ──── TV3 ─┼─→ 11e Tích hợp
                                  └─ 11d Kiểm thử ────────── TV4 ─┘
```

| Thành viên | Phần | Việc chính | Nhánh |
|---|---|---|---|
| TV1 | [11a](11a-mysql-ket-noi.md) | Đọc địa chỉ database từ biến môi trường, cấu hình kết nối | `phan-11a-ket-noi` |
| TV2 | [11b](11b-mysql-model-seed.md) | Kiểu cột, collation, bỏ `PRAGMA` | `phan-11b-model-seed` |
| TV3 | [11c](11c-mysql-chuyen-du-lieu.md) | Script chép dữ liệu SQLite → MySQL | `phan-11c-chuyen-du-lieu` |
| TV4 | [11d](11d-mysql-kiem-thu.md) | Chạy test trên cả hai database | `phan-11d-kiem-thu` |

## Bảng sở hữu file

Chỉ sửa file của mình. Giữ đúng bảng này thì gộp không bị conflict.

| File | Người sửa |
|---|---|
| `pyproject.toml`, `uv.lock`, `.gitignore`, `.env.example` | TV1, **ở bước 2**, trước khi chia nhánh |
| `src/english_study/config.py`, `__init__.py`, `tests/test_config.py` | TV1 |
| `src/english_study/models.py`, `seed.py` | TV2 |
| `src/english_study/copy_data.py`, `tests/test_copy_data.py` | TV3 |
| `tests/conftest.py`, `tests/test_database.py` | TV4 |
| `README.md` | Cả nhóm, ở phần 11e |

## Những điều cả nhóm thống nhất

| Mục | Giá trị |
|---|---|
| Phiên bản | MySQL **8.4** (LTS). Không dùng MariaDB: nó không có collation `utf8mb4_0900_as_ci` |
| Database chính | `english_study` |
| Database cho test | `english_study_test` (test sẽ **xoá sạch** database này) |
| User | `english_study` |
| Biến môi trường | `DATABASE_URL` cho app, `TEST_DATABASE_URL` cho test |
| Không đặt `DATABASE_URL` | App dùng SQLite như cũ |

## Bước 1: Cài MySQL (mỗi người tự làm trên máy mình)

> **Là gì?** Cài MySQL server, rồi tạo 2 database và 1 user cho dự án.
>
> **Vì sao cần?** Khác với SQLite, MySQL là một chương trình riêng chạy nền. App phải kết nối tới nó, nên nó phải được cài và đang chạy.

### macOS (Homebrew)

```bash
brew install mysql@8.4
echo "export PATH=\"$(brew --prefix)/opt/mysql@8.4/bin:\$PATH\"" >> ~/.zshrc
source ~/.zshrc
brew services start mysql@8.4
```

- Homebrew không tự đưa bản `@8.4` vào `PATH`, nên cần dòng thứ hai để gõ được lệnh `mysql`.
- `brew services start` bật MySQL và cho nó tự chạy mỗi lần đăng nhập máy. Tắt bằng `brew services stop mysql@8.4`.
- Lúc mới cài, `root` **chưa có mật khẩu**.

Đợi vài giây rồi kiểm tra, phải thấy `8.4.x`:

```bash
mysql -u root -e "SELECT VERSION();"
```

### Windows

1. Mở <https://dev.mysql.com/downloads/mysql/>, chọn phiên bản **8.4.x LTS**, hệ điều hành **Microsoft Windows**, rồi tải file **MSI Installer**.
   Trang có thể mời đăng nhập; bấm **No thanks, just start my download** để bỏ qua.
2. Chạy file vừa tải, chọn kiểu cài **Typical**. Cài xong, để **MySQL Configurator** tự mở.
3. Trong MySQL Configurator, giữ các giá trị mặc định và chú ý:
   - **Port**: `3306`.
   - **Root password**: đặt mật khẩu cho `root` và **ghi nhớ nó**.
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

### Cách nhanh: dùng script

Repo gốc có script làm thay phần "Tạo database và user" bên dưới và phần tạo `.env` ở bước 3:

```bash
uv run python -m english_study.setup_mysql
```

Nếu tự gõ lại trong repo riêng thì chưa có script này, hãy làm thủ công như sau. Làm tay một lần cũng giúp hiểu script đang làm gì.

### Tạo database và user (cả hai hệ điều hành)

Đăng nhập bằng `mysql -u root` (macOS, `root` chưa có mật khẩu) hoặc `mysql -u root -p` (Windows, hoặc `root` đã có mật khẩu). Nhập từng lệnh, **đổi mật khẩu** thành của bạn:

```sql
CREATE DATABASE english_study CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_as_ci;
CREATE DATABASE english_study_test CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_as_ci;

CREATE USER 'english_study'@'localhost' IDENTIFIED BY 'mat_khau_cua_ban';
GRANT ALL PRIVILEGES ON english_study.* TO 'english_study'@'localhost';
GRANT ALL PRIVILEGES ON english_study_test.* TO 'english_study'@'localhost';
```

- App dùng user riêng thay vì `root`: nếu lộ mật khẩu, người khác chỉ động được vào 2 database này.
- Nên đặt mật khẩu chỉ gồm chữ và số. Ký tự như `@ : / # %` phải mã hoá khi viết trong URL (`@` thành `%40`).

### Kiểm tra

```bash
mysql -u english_study -p -e "SELECT VERSION(); SHOW DATABASES;"
```

Thấy phiên bản `8.4.x` cùng 2 database vừa tạo là được.

## Bước 2: Khung chung (TV1 làm, đẩy lên `main` trước)

> **Là gì?** Thêm thư viện kết nối MySQL và file mẫu cho biến môi trường.
>
> **Vì sao cần?** Cả 4 nhánh đều cần thư viện này. Nếu mỗi người tự `uv add`, `uv.lock` chắc chắn bị conflict.

```bash
git switch main && git pull
uv add pymysql cryptography
```

- `pymysql`: **driver**, thư viện giúp Python nói chuyện với MySQL.
- `cryptography`: PyMySQL cần nó cho kiểu xác thực mặc định của MySQL 8 (`caching_sha2_password`).

Nếu `uv` báo lỗi chứng chỉ (`invalid peer certificate`), thêm `--system-certs` như ở phần 01.

Tạo file `.env.example`:

```bash
DATABASE_URL=mysql+pymysql://english_study:mat_khau_cua_ban@127.0.0.1:3306/english_study?charset=utf8mb4
TEST_DATABASE_URL=mysql+pymysql://english_study:mat_khau_cua_ban@127.0.0.1:3306/english_study_test?charset=utf8mb4
```

Thêm một dòng `.env` vào `.gitignore`, rồi:

```bash
git add pyproject.toml uv.lock .gitignore .env.example
git commit -m "Phần 11: thư viện và file mẫu cho MySQL" && git push
```

## Bước 3: Mỗi người tạo nhánh và file `.env`

```bash
git switch main && git pull
uv sync
cp .env.example .env          # Windows PowerShell: Copy-Item .env.example .env
git switch -c phan-11a-ket-noi    # đổi theo tên nhánh của bạn
```

Mở `.env`, thay `mat_khau_cua_ban` bằng mật khẩu thật ở **cả hai dòng**. File `.env` chứa mật khẩu nên **không bao giờ commit**; `git status` không được liệt kê nó.

Từ giờ có hai cách chạy:

```bash
uv run english-study                     # SQLite
uv run --env-file .env english-study     # MySQL (chỉ chạy được sau khi gộp 11a và 11b)
```

## Lỗi thường gặp

| Thông báo | Nguyên nhân | Cách sửa |
|---|---|---|
| `mysql: command not found` / `'mysql' is not recognized` | Chưa thêm `PATH` | Làm lại bước thêm `PATH`, rồi mở cửa sổ terminal mới |
| `Can't connect to MySQL server` (2003) | MySQL chưa chạy hoặc sai cổng | macOS: `brew services start mysql@8.4`. Windows: mở **Services**, tìm **MySQL84**, bấm **Start** |
| `Access denied for user` (1045) | Sai user hoặc mật khẩu | Kiểm tra `.env`, ký tự đặc biệt trong mật khẩu |
| `Access denied ... to database` (1044) | Thiếu quyền | Chạy lại hai lệnh `GRANT` |
| `Unknown database` (1049) | Chưa tạo database | Chạy lại lệnh `CREATE DATABASE` |
| `'cryptography' package is required` | Thiếu thư viện | `uv sync` |
| `Unknown collation: 'utf8mb4_0900_as_ci'` (1273) | Đang dùng MariaDB hoặc MySQL 5.7 | Cài MySQL 8.4 |

## 💬 Câu hỏi tự kiểm tra

- Vì sao `uv add` phải làm một lần trên `main`, trước khi chia nhánh?
- Vì sao cần database riêng cho test?
- `.env` và `.env.example` khác nhau thế nào? File nào được commit?
