"""/health goes red when the app's data dir or DB is not writable (code review 2026-12-13)."""
import os

from app import db
from app import main


def _point_db_at(monkeypatch, tmp_path):
    monkeypatch.setattr(db, "DATA_DIR", tmp_path)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "planner2.db")


def test_health_ok_when_writable(monkeypatch, tmp_path):
    _point_db_at(monkeypatch, tmp_path)
    out = main.health()
    assert isinstance(out, dict) and out["status"] == "ok"


def _deny(path):
    real = os.access

    def access(p, mode, *a, **kw):
        if str(p) == str(path) and mode & os.W_OK:
            return False
        return real(p, mode, *a, **kw)
    return access


def test_health_503_when_db_not_writable(monkeypatch, tmp_path):
    _point_db_at(monkeypatch, tmp_path)
    db.connect().close()                      # the DB file exists
    monkeypatch.setattr(main.os, "access", _deny(tmp_path / "planner2.db"))
    out = main.health()
    assert out.status_code == 503
    assert b"planner2.db" in out.body


def test_health_503_when_data_dir_not_writable(monkeypatch, tmp_path):
    _point_db_at(monkeypatch, tmp_path)
    monkeypatch.setattr(main.os, "access", _deny(tmp_path))
    out = main.health()
    assert out.status_code == 503
