"""ODFW paused the per-zone sections of the Recreation Report (the live page on 2026-10-29). The source must say so, keep the last good
reports, and never show the paused page as fresh zone data."""
from pathlib import Path

import pytest
from sqlalchemy import select

from app.models import RawFetch, Report
from app.scheduler import source_status
from app.seed import seed_waterbodies
from app.sources import odfw_report

FIX = Path(__file__).parent / "fixtures" / "odfw_report"
GOOD, PAUSED = (FIX / "index.html").read_bytes(), (FIX / "paused.html").read_bytes()


def test_the_paused_page_is_named_as_paused_not_as_a_missing_section():
    with pytest.raises(odfw_report.ZonesPaused, match="paused"):
        odfw_report.parse(PAUSED)
    assert odfw_report.parse(GOOD).zones                       # the normal page still parses
    # The notice was already on the 2026-10-16 page while zones were still listed, so it only counts when no zones are left. A page
    # with neither zones nor the notice (a real layout change) must stay an ordinary parse failure.
    with pytest.raises(odfw_report.ParseError) as e:
        odfw_report.parse(PAUSED.replace(b"pausing updates", b"changing things"))
    assert not isinstance(e.value, odfw_report.ZonesPaused)


def test_a_paused_fetch_keeps_the_last_good_reports_and_marks_the_source_stale(session):
    seed_waterbodies(session)
    assert odfw_report.ingest(session, odfw_report.URL, 200, GOOD)
    before = sorted(session.scalars(select(Report.id)))
    assert odfw_report.ingest(session, odfw_report.URL, 200, PAUSED) == []
    assert sorted(session.scalars(select(Report.id))) == before            # last good data untouched
    last = session.scalar(select(RawFetch).where(RawFetch.source == "odfw_report").order_by(RawFetch.id.desc()))
    assert last.parse_ok == 0 and "paused" in last.error                    # stale, with the reason, never fresh
    st = source_status()["odfw_report"]
    assert st["stale"] and "paused" in st["last_error"]


def test_the_job_result_carries_the_reason_so_the_log_line_explains_the_failure(session):
    r = odfw_report.run_job(session, lambda u: (200, PAUSED))
    assert r["ok"] is False and "paused" in r["error"]
    assert odfw_report.run_job(session, lambda u: (200, GOOD))["ok"] is True
