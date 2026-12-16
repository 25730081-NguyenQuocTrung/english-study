# Phần 01: Khởi tạo dự án

**Mục tiêu:** có một dự án Python sạch, quản lý bằng `uv`, cài sẵn Flask và các thư viện cần dùng.

## Kiến thức trước khi làm: uv giống npm

`uv` là công cụ quản lý Python + thư viện, rất nhanh, thay cho `pip` + `venv`. Nếu bạn biết npm thì gần như đã biết uv:

| npm (JavaScript) | uv (Python) | Kết quả |
|---|---|---|
| `npm init` | `uv init` | Tạo file cấu hình dự án |
| `package.json` | `pyproject.toml` | Khai báo tên, phiên bản, thư viện, công cụ |
| `npm install flask` | `uv add flask` | Ghi vào `dependencies` và cài luôn |
| `npm install -D jest` | `uv add --dev pytest` | Ghi vào nhóm thư viện dev |
| `package-lock.json` | `uv.lock` | Khoá phiên bản chính xác |
| `node_modules/` | `.venv/` | Nơi chứa thư viện đã cài |
| `npm install` | `uv sync` | Cài lại đúng theo file cấu hình + lock |
| `npx <lệnh>` | `uv run <lệnh>` | Chạy lệnh trong môi trường của dự án |

## Bước 1: Cài uv

> **Là gì?** uv là công cụ quản lý Python: cài phiên bản Python, tạo môi trường ảo, cài thư viện, chạy lệnh.
>
> **Vì sao cần?** Mỗi dự án cần thư viện riêng với phiên bản riêng. Cài thẳng vào Python của máy dễ xung đột giữa các dự án. uv gom mọi việc vào một công cụ và nhanh hơn pip nhiều lần.

```bash
# macOS
brew install uv
# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

## Bước 2: Tạo dự án bằng `uv init`

> **Là gì?** Lệnh `uv init` tạo bộ khung dự án: file cấu hình `pyproject.toml`, thư mục code, git.
>
> **Vì sao cần?** Mọi dự án Python hiện đại cần một file khai báo "tôi là ai, cần gì" để người khác (và chính bạn trên máy khác) cài lại được. Để uv sinh khung giúp tránh gõ sai cú pháp và tiết kiệm thời gian.

```bash
uv init --package --python 3.12 english-study
cd english-study
```

- `--package`: tạo dự án dạng **package cài đặt được**, có thư mục `src/` và lệnh chạy riêng (thay vì một file `main.py` đơn lẻ).
- `--python 3.12`: chọn phiên bản Python; uv tự tải nếu máy chưa có.

uv sinh ra:

```
english-study/
├── .git/                     # uv tự chạy git init
├── .gitignore
├── .python-version           # "3.12"
├── README.md
├── pyproject.toml
└── src/english_study/__init__.py   # có sẵn hàm main() in "Hello from english-study!"
```

Mở `pyproject.toml`, bạn sẽ thấy khoảng như sau:

```toml
[project]
name = "english-study"
version = "0.1.0"
description = "Add your description here"
readme = "README.md"
authors = [
    { name = "Tên bạn", email = "email@cua.ban" }   # lấy từ git config
]
requires-python = ">=3.12"
dependencies = []

[project.scripts]
english-study = "english_study:main"

[build-system]
requires = ["uv_build>=0.12,<0.13"]
build-backend = "uv_build"
```

> **Vì sao dùng `src/`?** Để khi chạy test, Python phải import package *đã cài*, không vô tình import
> thư mục hiện tại. Phát hiện sớm lỗi quên khai báo file.

## Bước 3: Thêm thư viện bằng `uv add`

> **Là gì?** Khai báo và cài các thư viện app cần dùng.
>
> **Vì sao cần?** Không ai viết web server, ORM từ đầu; ta đứng trên vai Flask và SQLAlchemy. Dùng `uv add` thay vì `pip install` để thư viện được **ghi lại** vào `pyproject.toml` và `uv.lock`. Nếu không ghi lại, người khác clone repo về sẽ không biết phải cài gì.

```bash
uv add flask flask-sqlalchemy platformdirs
uv add --dev pytest ruff
```

> **Gặp lỗi `invalid peer certificate: UnknownIssuer`?** Mạng của bạn (công ty, trường, phần mềm diệt virus...) đang
> kiểm tra kết nối HTTPS bằng chứng chỉ riêng. Chứng chỉ đó có trong máy, nhưng uv mặc định chỉ tin bộ chứng chỉ gốc
> nó mang theo. Bảo uv dùng chứng chỉ của hệ điều hành:
>
> ```bash
> uv add --system-certs flask flask-sqlalchemy platformdirs
> ```
>
> Để khỏi phải gõ mỗi lần, thêm vào `~/.zshrc` (macOS) rồi mở terminal mới:
>
> ```bash
> export UV_SYSTEM_CERTS=1
> ```
>
> Windows (PowerShell): `setx UV_SYSTEM_CERTS 1` rồi mở terminal mới.

Mỗi lệnh `uv add` làm 3 việc: **ghi** tên thư viện vào `pyproject.toml`, **cập nhật** `uv.lock`, **cài** vào `.venv/`.
Mở lại `pyproject.toml`, uv đã tự thêm:

```toml
dependencies = [
    "flask>=3.1.2",
    "flask-sqlalchemy>=3.1.1",
    "platformdirs>=4.5.0",
]

[dependency-groups]
dev = [
    "pytest>=8.4.2",
    "ruff>=0.14.0",
]
```

(Số phiên bản là bản mới nhất lúc bạn chạy lệnh, có thể khác ở trên. Repo gốc ghi gọn hơn như `flask>=3.0`; cả hai đều đúng.)

| Thư viện | Dùng để |
|----------|---------|
| `flask` | Web framework |
| `flask-sqlalchemy` | SQLAlchemy (ORM) tích hợp sẵn với Flask |
| `platformdirs` | Tìm thư mục lưu dữ liệu đúng chuẩn của mỗi hệ điều hành |
| `pytest` *(dev)* | Viết và chạy test |
| `ruff` *(dev)* | Kiểm tra lỗi và định dạng code (linter) |

**`dependencies` vs `dev`:** nhóm thứ nhất là thứ app cần **khi chạy**; nhóm dev chỉ cần **khi phát triển**, người dùng cuối không cần.

## Bước 4: Sửa tay những gì uv không tự làm

> **Là gì?** Chỉnh những phần riêng của dự án mà công cụ không thể đoán: mô tả, lệnh chạy, cấu hình công cụ.
>
> **Vì sao cần?** uv chỉ sinh khung chung. Lệnh `english-study` phải trỏ đúng hàm khởi chạy của dự án, và pytest/ruff cần biết tìm test ở đâu, kiểm tra luật nào. Gom cấu hình vào một file giúp cả nhóm dùng chung một chuẩn.

`pyproject.toml` là file văn bản bình thường: uv sinh khung, phần riêng của dự án bạn tự sửa.

**4.1. Mô tả dự án.** Đổi dòng `description`:

```toml
description = "Ứng dụng web flashcard và quiz học tiếng Anh"
```

**4.2. Lệnh chạy app.** uv trỏ lệnh `english-study` vào `main()` trong `__init__.py`. Dự án này đặt `main()` ở file riêng
`server.py`, nên sửa thành:

```toml
[project.scripts]
english-study = "english_study.server:main"
```

Cú pháp `"module:hàm"`: gõ `english-study` trong terminal = gọi `english_study.server.main()`.

**4.3. Cấu hình công cụ.** Thêm vào **cuối file** (uv không bao giờ tự sinh phần này, giống cấu hình ESLint/Jest trong `package.json`):

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]

[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B"]
```

- `testpaths`: pytest chỉ tìm test trong thư mục `tests/`.
- Ruff: dòng tối đa 100 ký tự; luật `E/F` lỗi cơ bản, `I` sắp xếp import, `UP` dùng cú pháp Python mới, `B` bug thường gặp.

> Khác biệt nhỏ với repo gốc: repo gốc dùng build backend `hatchling` và `requires-python = ">=3.11"`.
> Bản uv sinh ra dùng `uv_build` và `>=3.12`. Không cần đổi: cả hai đều đóng gói được thư mục `src/english_study`.

## Bước 5: Tạo khung thư mục và file khởi chạy tạm

> **Là gì?** Tạo sẵn các thư mục sẽ dùng và một file khởi chạy tạm để kiểm tra mọi thứ đã nối đúng.
>
> **Vì sao cần?** Flask tìm giao diện ở `templates/`, file tĩnh ở `static/`; test nằm ở `tests/`. File chạy tạm giúp kiểm tra **ngay bây giờ** rằng lệnh `english-study` hoạt động, trước khi viết code thật. Sai từ sớm thì sửa dễ.

```bash
mkdir -p src/english_study/templates src/english_study/static src/english_study/data tests
touch src/english_study/data/__init__.py
```

`data/__init__.py` biến `data` thành package để sau này đọc file CSV bằng `importlib.resources` (phần 05).

Xoá hàm `main()` mẫu trong `src/english_study/__init__.py` (để file trống; phần 02 sẽ viết lại), rồi tạo
`src/english_study/server.py`:

```python
def main() -> None:
    print("Xin chào English Study")
```

Thêm vài dòng vào `.gitignore` mà uv tạo sẵn (để file có đủ như sau):

```gitignore
__pycache__/
*.py[cod]
.venv/
.pytest_cache/
.ruff_cache/
build/
dist/
*.spec
*.db
.DS_Store
```

> `*.db` bị bỏ qua vì database là dữ liệu cá nhân của người dùng, không phải mã nguồn.

Sau khi sửa tay `pyproject.toml`, chạy lại để uv cập nhật:

```bash
uv sync
```

## ✅ Kiểm tra

```bash
uv run english-study        # in ra "Xin chào English Study"
uv run python -c "import flask; print(flask.__version__)"
uv run pytest               # "no tests ran": bình thường, chưa có test
```

Thử như người khác clone repo về: xoá `.venv/` rồi `uv sync`, mọi thứ được cài lại giống hệt nhờ `uv.lock`.

```bash
git add . && git commit -m "Phần 01: khởi tạo dự án"
```

**Commit cả `uv.lock`** (giống commit `package-lock.json`), **không** commit `.venv/` (giống `node_modules/`).

## 🧠 Ghi nhớ

- `pyproject.toml` là chuẩn hiện đại (PEP 621) thay cho `setup.py` + `requirements.txt`.
- Dùng lệnh (`uv init`, `uv add`) để sinh và cập nhật file; sửa tay những phần riêng (mô tả, lệnh chạy, cấu hình công cụ).
- Lock file đảm bảo **tái lập được** môi trường (reproducible).
- `uv run <lệnh>` chạy lệnh bên trong môi trường ảo mà không cần `activate`.

## 💬 Câu hỏi tự kiểm tra

- `uv add flask` làm những việc gì?
- Khác nhau giữa `dependencies` và `dependency-groups.dev`?
- `english-study = "english_study.server:main"` hoạt động thế nào?
- Vì sao commit `uv.lock` nhưng không commit `.venv/`?
