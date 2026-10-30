"""Keep the database from growing without bound.

Every poll stores the raw response before parsing (AGENTS.md rule 5). The high-frequency sources, USGS and NWS above all, put
megabytes a day into `raw_fetch.body`, and the nightly backup copies all of it. Once a response is parsed and old enough to
have lost its debugging value, its body is blanked. The row stays (url, time, status, hash, parse result) because readings
point at it. For the fire and tide sources the newest good body of every url also stays, because their views re-read it.
(USGS pages carry a unique cursor in the url, so "newest per url" would protect every page and prune nothing.)

Nothing points at a USGS or NWS fetch row (readings and forecasts live in their own tables), so those rows are deleted after
ROW_KEEP_DAYS. A forecast is only ever read as the newest one per waterbody, so older cached forecasts are dropped.

Weekly and daily sources (stocking, reports, OHA, fish counts) are small and are kept whole, so are never listed here.
"""
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, exists, func, select, update
from sqlalchemy.orm import Session, aliased

from app.models import ForecastCache, GaugeReading, RawFetch

PARSED_ONCE = ("usgs", "nws", "corps", "nwps")  # everything the app uses is already in typed tables
REREAD = ("nifc", "odf_fire", "noaa_tides")      # a view parses the latest stored body again
SHORT_KEEP = {"nws": 1}                          # hourly forecasts for about 70 points: a day is enough to debug a parse failure
UNREFERENCED = ("usgs", "nws")                   # no other table points at their fetch rows
ROW_KEEP_DAYS = 30


def _before(days: float) -> str:
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat(timespec="seconds")


def prune_bodies(session: Session, keep_days: int) -> int:
    """Blank the stored body of old, bulky responses and drop very old USGS/NWS fetch rows. Returns how many bodies were
    emptied. keep_days <= 0 disables pruning."""
    if keep_days <= 0:
        return 0
    newest_good = select(func.max(RawFetch.id)).where(RawFetch.status == 200, RawFetch.parse_ok == 1).group_by(RawFetch.source, RawFetch.url)
    n = 0
    for source in PARSED_ONCE:
        n += session.execute(update(RawFetch).where(RawFetch.source == source, RawFetch.body.is_not(None),
                             RawFetch.fetched_at < _before(min(keep_days, SHORT_KEEP.get(source, keep_days)))).values(body=None)).rowcount
    n += session.execute(update(RawFetch).where(RawFetch.source.in_(REREAD), RawFetch.body.is_not(None), RawFetch.fetched_at < _before(keep_days),
                                                RawFetch.id.not_in(newest_good)).values(body=None)).rowcount
    session.execute(delete(RawFetch).where(RawFetch.source.in_(UNREFERENCED), RawFetch.fetched_at < _before(max(ROW_KEEP_DAYS, keep_days))))
    session.commit()
    return n


def prune_forecasts(session: Session, waterbody_id: int | None = None) -> int:
    """Keep only the newest cached forecast per waterbody (or for one waterbody). The cache is only ever read newest-first."""
    newer = aliased(ForecastCache)
    stmt = delete(ForecastCache).where(exists().where(newer.waterbody_id == ForecastCache.waterbody_id, newer.fetched_at > ForecastCache.fetched_at))
    if waterbody_id is not None:
        stmt = stmt.where(ForecastCache.waterbody_id == waterbody_id)
    n = session.execute(stmt).rowcount
    session.commit()
    return n


def prune_readings(session: Session, keep_days: int) -> int:
    """Delete stream-gauge readings older than keep_days. Only the last 7 days are ever read. keep_days <= 0 disables pruning."""
    if keep_days <= 0:
        return 0
    cutoff = (datetime.now(timezone.utc) - timedelta(days=keep_days)).isoformat(timespec="minutes")
    n = session.execute(delete(GaugeReading).where(GaugeReading.observed_at < cutoff)).rowcount
    session.commit()
    return n
