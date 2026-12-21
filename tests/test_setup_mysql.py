"""The parts of setup_mysql that do not need a MySQL server."""

import pytest
from sqlalchemy import make_url

from english_study.setup_mysql import database_urls, read_env, saved_password, write_env


def test_new_env_file_can_be_read_back(tmp_path):
    env = tmp_path / ".env"
    write_env(env, database_urls("127.0.0.1", 3306, "p@ss/word"))
    assert saved_password(read_env(env)) == "p@ss/word"
    assert make_url(read_env(env)["TEST_DATABASE_URL"]).database == "english_study_test"


def test_other_lines_in_env_are_kept(tmp_path):
    env = tmp_path / ".env"
    env.write_text("# ghi chú\nOTHER=1\nDATABASE_URL=\n", "utf-8")
    write_env(env, {"DATABASE_URL": "new"})
    assert env.read_text("utf-8") == "# ghi chú\nOTHER=1\nDATABASE_URL=new\n"


def test_example_password_is_not_a_real_password():
    assert saved_password(database_urls("127.0.0.1", 3306, "mat_khau_cua_ban")) is None


def test_refuses_env_of_another_database():
    with pytest.raises(ValueError):
        saved_password({"DATABASE_URL": "mysql+pymysql://me:x@db.example/other"})
