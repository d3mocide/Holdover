"""Raw responses are kept for debugging, but the bulky ones must not grow the database (and every nightly backup) forever."""
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.models import RawFetch
from app.retention import prune_bodies


def _row(session, source, url, days_old, body=b"x" * 1000, ok=1, status=200):
    at = (datetime.now(timezone.utc) - timedelta(days=days_old)).isoformat(timespec="seconds")
    r = RawFetch(source=source, url=url, fetched_at=at, status=status, content_hash="h", body=body, parse_ok=ok)
    session.add(r)
    session.commit()
    return r.id


def _has_body(session, rid):
    return session.get(RawFetch, rid).body is not None


def test_old_bulky_bodies_are_blanked_but_the_row_and_recent_bodies_stay(session):
    old, newest_old = _row(session, "usgs", "u", 30), _row(session, "usgs", "u", 20)
    recent = _row(session, "usgs", "u", 1)
    assert prune_bodies(session, 14) == 2
    assert not _has_body(session, old) and not _has_body(session, newest_old) and _has_body(session, recent)
    assert session.get(RawFetch, old).url == "u" and session.get(RawFetch, old).parse_ok == 1   # readings still point at the row


def test_the_newest_good_body_of_every_url_survives_even_when_old(session):
    only = _row(session, "noaa_tides", "station-a", 90)              # a source that has gone quiet: the views still re-read it
    older, newest = _row(session, "nifc", "n", 40), _row(session, "nifc", "n", 30)
    failed = _row(session, "nifc", "n", 25, ok=0)                     # a later failure must not displace the last good body
    prune_bodies(session, 14)
    assert _has_body(session, only) and _has_body(session, newest) and not _has_body(session, older) and not _has_body(session, failed)


def test_paged_usgs_urls_with_unique_cursors_are_still_pruned(session):
    ids = [_row(session, "usgs", f"https://api/items?cursor={i}", 10) for i in range(3)]   # each page is the only fetch of its url
    assert prune_bodies(session, 3) == 3 and not any(_has_body(session, i) for i in ids)


def test_small_weekly_sources_and_a_disabled_setting_are_left_alone(session):
    a, b = _row(session, "odfw_report", "r", 400), _row(session, "odfw_report", "r", 300)
    c, d = _row(session, "nws", "f", 30), _row(session, "nws", "f", 1)
    assert prune_bodies(session, 0) == 0 and _has_body(session, c)   # 0 = keep everything
    prune_bodies(session, 14)
    assert _has_body(session, a) and _has_body(session, b)           # stocking, reports, OHA and fish counts are never pruned
    assert not _has_body(session, c) and _has_body(session, d)
    assert session.scalar(select(RawFetch.id).where(RawFetch.id == c)) == c


def test_nws_bodies_go_after_a_day_and_usgs_nws_rows_after_a_month(session):
    nws_old, nws_new = _row(session, "nws", "f", 2), _row(session, "nws", "f", 0.1)
    usgs_mid, usgs_ancient = _row(session, "usgs", "u1", 10), _row(session, "usgs", "u2", 45)
    corps_old = _row(session, "corps", "c", 5)
    prune_bodies(session, 3)
    assert not _has_body(session, nws_old) and _has_body(session, nws_new)       # nws is capped at one day, below the 3-day default
    assert session.get(RawFetch, usgs_mid) is not None and not _has_body(session, usgs_mid)
    assert session.get(RawFetch, usgs_ancient) is None                              # nothing references it, so the row goes too
    assert session.get(RawFetch, corps_old) is not None                             # corps readings keep their raw_fetch_id: row stays


def test_only_the_newest_cached_forecast_per_waterbody_is_kept(session):
    from app.models import ForecastCache
    from app.retention import prune_forecasts
    for wb, at in [(1, "2026-10-01"), (1, "2026-10-02"), (1, "2026-10-03"), (2, "2026-10-01"), (2, "2026-10-02")]:
        session.add(ForecastCache(waterbody_id=wb, fetched_at=at, payload_json="{}"))
    session.commit()
    assert prune_forecasts(session, 2) == 1                                         # one waterbody only
    assert session.query(ForecastCache).filter_by(waterbody_id=1).count() == 3
    assert prune_forecasts(session) == 2
    assert sorted((f.waterbody_id, f.fetched_at) for f in session.query(ForecastCache)) == [(1, "2026-10-03"), (2, "2026-10-02")]


def test_an_identical_repeat_of_a_parsed_only_response_keeps_no_second_body(session):
    from app.http import store_fetch
    first, same = store_fetch(session, "nws", "f", 200, b"forecast")
    first.parse_ok = 1
    second, same = store_fetch(session, "nws", "f", 200, b"forecast")
    assert same and second.body is None and first.body == b"forecast" and second.content_hash == first.content_hash
    second.parse_ok = 1
    third, same = store_fetch(session, "nws", "f", 200, b"changed")
    assert not same and third.body == b"changed"
    a, _ = store_fetch(session, "nifc", "n", 200, b"fire"); a.parse_ok = 1
    b, same = store_fetch(session, "nifc", "n", 200, b"fire")
    assert same and b.body == b"fire"                                               # sources whose views re-read the latest body keep it


def test_gauge_readings_older_than_the_cap_are_deleted_and_recent_ones_kept(session):
    from app.models import GaugeReading
    from app.retention import prune_readings
    def at(days): return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat(timespec="minutes")
    for d in (200, 91, 89, 1, 0):
        session.add(GaugeReading(gauge_id=1, parameter="discharge_cfs", value=1.0, observed_at=at(d)))
    session.commit()
    assert prune_readings(session, 0) == 0 and session.query(GaugeReading).count() == 5   # 0 keeps everything
    assert prune_readings(session, 90) == 2 and session.query(GaugeReading).count() == 3
