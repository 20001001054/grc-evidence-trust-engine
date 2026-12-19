from datetime import date

from trust_engine import demo
from trust_engine.engine.runner import latest_assessment


def count(conn, table):
    return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def test_autoseed_fills_an_empty_database_once(conn, store, monkeypatch):
    monkeypatch.delenv("TRUST_ENGINE_AUTOSEED", raising=False)
    assert demo.autoseed_if_empty(conn, date(2026, 11, 1), store=store) is True
    assert count(conn, "evidence_artifact") == 7 and count(conn, "control_evidence_link") == len(demo.LINKS)
    assert latest_assessment(conn, "PAM-01") is not None
    # a database that already holds evidence is never touched again
    assert demo.autoseed_if_empty(conn, date(2026, 11, 1), store=store) is False
    assert count(conn, "evidence_artifact") == 7


def test_autoseed_can_be_switched_off(conn, store, monkeypatch):
    monkeypatch.setenv("TRUST_ENGINE_AUTOSEED", "0")
    assert demo.autoseed_if_empty(conn, store=store) is False
    assert count(conn, "evidence_artifact") == 0
