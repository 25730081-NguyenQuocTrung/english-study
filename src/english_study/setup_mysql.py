"""Create the MySQL databases, the app's user and the .env file. Safe to run again.

uv run python -m english_study.setup_mysql
"""

import argparse
import getpass
import secrets
import sys
from pathlib import Path

import pymysql
from sqlalchemy import URL, make_url

APP_USER = "english_study"
DATABASES = {"DATABASE_URL": "english_study", "TEST_DATABASE_URL": "english_study_test"}
PLACEHOLDER_PASSWORD = "mat_khau_cua_ban"  # the value in .env.example
ACCESS_DENIED = 1045

NO_SERVER = """Không kết nối được MySQL ở {host}:{port}. Cài và bật MySQL trước:
  macOS:   brew install mysql@8.4 && brew services start mysql@8.4
  Windows: tải MySQL 8.4 (MSI) tại https://dev.mysql.com/downloads/mysql/, rồi bật trong Services
Chi tiết lỗi: {error}"""


# ---------- .env ----------


def read_env(path: Path) -> dict[str, str]:
    values = {}
    if path.exists():
        for line in path.read_text("utf-8").splitlines():
            key, sep, value = line.partition("=")
            if sep and not key.lstrip().startswith("#"):
                values[key.strip()] = value.strip().strip("\"'")
    return values


def write_env(path: Path, values: dict[str, str]) -> None:
    """Set these keys and keep every other line as it is."""
    lines = path.read_text("utf-8").splitlines() if path.exists() else []
    kept = [line for line in lines if line.partition("=")[0].strip() not in values]
    path.touch(mode=0o600)  # the file holds a password
    path.write_text("\n".join([*kept, *(f"{k}={v}" for k, v in values.items())]) + "\n", "utf-8")


def saved_password(env: dict[str, str]) -> str | None:
    """The app user's password already in .env. Raises ValueError if .env is for another setup."""
    password = None
    for key, database in DATABASES.items():
        if not env.get(key):
            continue
        url = make_url(env[key])
        if (url.username, url.database) != (APP_USER, database):
            raise ValueError(f"{key} trong .env đang trỏ tới database khác.")
        if url.password != PLACEHOLDER_PASSWORD:
            password = password or url.password
    return password


def database_urls(host: str, port: int, password: str) -> dict[str, str]:
    return {
        key: URL.create(
            "mysql+pymysql", APP_USER, password, host, port, database, {"charset": "utf8mb4"}
        ).render_as_string(hide_password=False)
        for key, database in DATABASES.items()
    }


# ---------- MySQL ----------


def connect_as_admin(host: str, port: int, user: str) -> pymysql.Connection:
    """Try an empty password first (Homebrew's default), then ask."""
    try:
        return pymysql.connect(host=host, port=port, user=user, password="")
    except pymysql.err.OperationalError as error:
        if error.args[0] != ACCESS_DENIED:
            raise
    password = getpass.getpass(f"Mật khẩu MySQL của {user}: ")
    return pymysql.connect(host=host, port=port, user=user, password=password)


def can_log_in(host: str, port: int, password: str | None) -> bool:
    if not password:
        return False
    try:
        pymysql.connect(host=host, port=port, user=APP_USER, password=password).close()
    except pymysql.err.OperationalError as error:
        if error.args[0] != ACCESS_DENIED:
            raise
        return False
    return True


def check_version(cursor) -> str:
    cursor.execute("SELECT VERSION()")
    version = cursor.fetchone()[0]
    if "mariadb" in version.lower() or int(version.split(".")[0]) < 8:
        sys.exit(f"Cần MySQL 8 trở lên (nên dùng 8.4), server này là {version}.")
    return version


def user_exists(cursor) -> bool:
    cursor.execute(
        "SELECT COUNT(*) FROM mysql.user WHERE user = %s AND host = 'localhost'", (APP_USER,)
    )
    return cursor.fetchone()[0] > 0


def create_databases(cursor) -> None:
    for database in DATABASES.values():
        cursor.execute("SHOW DATABASES LIKE %s", (database,))
        existed = cursor.fetchone() is not None
        if not existed:
            cursor.execute(
                f"CREATE DATABASE `{database}` CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_as_ci"
            )
        cursor.execute(f"GRANT ALL PRIVILEGES ON `{database}`.* TO %s@'localhost'", (APP_USER,))
        print(f"✓ Database {database}: {'đã có, giữ nguyên dữ liệu' if existed else 'đã tạo'}")


def setup(host: str, port: int, admin: str, env_path: Path) -> None:
    password = saved_password(read_env(env_path))
    with connect_as_admin(host, port, admin) as connection, connection.cursor() as cursor:
        print(f"✓ Đã kết nối MySQL {check_version(cursor)}")

        if not user_exists(cursor):
            password = password or secrets.token_hex(16)
            cursor.execute(
                "CREATE USER %s@'localhost' IDENTIFIED BY %s",
                (APP_USER, password),
            )
            print(f"✓ User {APP_USER}: đã tạo")
        elif can_log_in(host, port, password):
            print(f"✓ User {APP_USER}: đã có, mật khẩu trong .env đúng")
        else:
            print(f"User {APP_USER} đã có, nhưng .env không có mật khẩu đúng của user này.")
            if input("Đặt lại mật khẩu cho user này? [y/N] ").strip().lower() != "y":
                sys.exit("Đã dừng, chưa thay đổi gì.")
            password = password or secrets.token_hex(16)
            cursor.execute("ALTER USER %s@'localhost' IDENTIFIED BY %s", (APP_USER, password))
            print(f"✓ User {APP_USER}: đã đặt lại mật khẩu")

        create_databases(cursor)

    write_env(env_path, database_urls(host, port, password))
    for database in DATABASES.values():
        pymysql.connect(
            host=host, port=port, user=APP_USER, password=password, database=database
        ).close()
    print("✓ File .env: đã ghi, đăng nhập thử thành công")


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m english_study.setup_mysql")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=3306)
    parser.add_argument("--admin", default="root", help="user MySQL có quyền tạo database")
    args = parser.parse_args()

    if not Path(".env.example").exists():
        sys.exit("Hãy chạy lệnh này ở thư mục gốc của dự án.")
    try:
        setup(args.host, args.port, args.admin, Path(".env"))
    except ValueError as error:
        sys.exit(f"{error} Đổi tên file .env rồi chạy lại.")
    except pymysql.err.OperationalError as error:
        if error.args[0] == ACCESS_DENIED:
            sys.exit(f"MySQL từ chối đăng nhập, kiểm tra lại mật khẩu. ({error.args[1]})")
        if error.args[0] in (2002, 2003):
            sys.exit(NO_SERVER.format(host=args.host, port=args.port, error=error.args[1]))
        sys.exit(f"MySQL báo lỗi: {error.args[1]}")

    print("""
Xong! Bước tiếp theo:
  uv run --env-file .env pytest                              # chạy test trên MySQL
  uv run --env-file .env python -m english_study.copy_data   # nếu muốn chép dữ liệu SQLite cũ
  uv run --env-file .env english-study --port 8000           # mở app (chép dữ liệu trước)""")


if __name__ == "__main__":
    main()
