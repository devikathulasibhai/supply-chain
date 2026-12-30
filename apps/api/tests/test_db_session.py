"""get_db: the read-only connection can be used from the route's thread (OV-08 plan §18 #16)."""

import sqlite3
import threading

import pytest

from app.db import session


@pytest.fixture
def database(tmp_path, monkeypatch):
    path = tmp_path / "olist.db"
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE t (x INTEGER)")
    conn.execute("INSERT INTO t VALUES (1)")
    conn.commit()
    conn.close()
    monkeypatch.setenv("DATABASE_PATH", str(path))
    return path


def test_the_connection_works_in_another_thread(database):
    dependency = session.get_db()
    conn = next(dependency)
    found, failed = [], []

    def use():
        try:
            found.append(conn.execute("SELECT x FROM t").fetchone()[0])
        except sqlite3.Error as exc:  # ProgrammingError before the fix
            failed.append(exc)

    worker = threading.Thread(target=use)
    worker.start()
    worker.join()
    dependency.close()
    assert failed == [] and found == [1]


def test_the_connection_is_still_read_only(database):
    dependency = session.get_db()
    conn = next(dependency)
    with pytest.raises(sqlite3.OperationalError):
        conn.execute("INSERT INTO t VALUES (2)")
    dependency.close()
