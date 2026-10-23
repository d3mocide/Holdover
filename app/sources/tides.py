"""NOAA CO-OPS high/low predictions. Public raw cache, one station per job; never request-time fetching."""
import json
import math
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

from sqlalchemy import select

from app.http import http_fetch, store_fetch
from app.models import RawFetch
from app.tide_stations import STATIONS

SOURCE = 'noaa_tides'
BASE = 'https://api.tidesandcurrents.noaa.gov/api/prod/datagetter'


def parse(body):
    try:
        data = json.loads(body)
        if not isinstance(data, dict) or not isinstance(data.get('predictions'), list) or not 1 <= len(data['predictions']) <= 40:
            raise ValueError('missing or oversized prediction series')
        rows = {}
        for row in data['predictions']:
            at = datetime.strptime(row['t'], '%Y-%m-%d %H:%M').replace(tzinfo=timezone.utc).isoformat()
            value = float(row['v'])
            if not math.isfinite(value) or row['type'] not in ('H', 'L'):
                raise ValueError('invalid tide prediction')
            item = {'at': at, 'height_ft': value, 'kind': row['type']}
            if at in rows and rows[at] != item:
                raise ValueError('conflicting tide predictions')
            rows[at] = item
        out = sorted(rows.values(), key=lambda row: row['at'])
        if datetime.fromisoformat(out[-1]['at']) - datetime.fromisoformat(out[0]['at']) > timedelta(days=8):
            raise ValueError('prediction window exceeds eight days')
        if any(datetime.fromisoformat(b['at']) - datetime.fromisoformat(a['at']) > timedelta(hours=24) for a, b in zip(out, out[1:])):
            raise ValueError('prediction series has missing days')
        return out
    except (ValueError, TypeError, KeyError) as exc:
        raise ValueError(f'Invalid NOAA tide response: {exc}') from exc


def station_rows(session, station):
    return select(RawFetch).where(RawFetch.source == SOURCE, RawFetch.url.startswith(f'{BASE}?station={station}&')).order_by(RawFetch.id.desc())


def run_job(session, fetch=http_fetch, now=None):
    now = now or datetime.now(timezone.utc)
    pending = []
    for station in STATIONS:
        last = session.scalar(station_rows(session, station['id']).limit(1))
        if last and now - datetime.fromisoformat(last.fetched_at) < timedelta(hours=24 if last.parse_ok else 6):
            continue
        pending.append((last.fetched_at if last else '', station['id']))
    if not pending:
        return {'ok': True, 'skipped': 'tide predictions are current or retry is deferred'}
    station = min(pending)[1]
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    end = start + timedelta(days=7)
    url = BASE + '?' + urlencode({'station': station, 'product': 'predictions', 'application': 'Holdover',
        'begin_date': start.strftime('%Y%m%d'), 'end_date': (end - timedelta(days=1)).strftime('%Y%m%d'),
        'datum': 'MLLW', 'time_zone': 'gmt', 'units': 'english', 'interval': 'hilo', 'format': 'json'})
    status, body = fetch(url)
    raw, _ = store_fetch(session, SOURCE, url, status, body)
    try:
        if status != 200:
            raise ValueError(f'HTTP {status}')
        rows = parse(body)
        if any(not start <= datetime.fromisoformat(row['at']) < end for row in rows):
            raise ValueError('predictions outside the requested window')
        # High/low predictions should cover the requested window, not an unexpected partial response.
        if datetime.fromisoformat(rows[0]['at']) > start + timedelta(hours=24) or datetime.fromisoformat(rows[-1]['at']) < end - timedelta(hours=24):
            raise ValueError('incomplete prediction window')
        raw.parse_ok = 1
    except ValueError as exc:
        raw.parse_ok, raw.error = 0, str(exc)
    session.commit()
    return {'ok': bool(raw.parse_ok), 'station': station, **({'error': raw.error} if raw.error else {})}


def cached(session, now=None):
    now = now or datetime.now(timezone.utc)
    out = []
    for station in STATIONS:
        query = station_rows(session, station['id'])
        latest = session.scalar(query.limit(1))
        good = session.scalar(query.where(RawFetch.parse_ok == 1, RawFetch.status == 200).limit(1))
        rows = parse(good.body) if good else []
        stale = not good or bool(latest and latest.parse_ok == 0)
        if good:
            at = datetime.fromisoformat(good.fetched_at)
            stale = stale or at > now or now - at > timedelta(hours=48) or datetime.fromisoformat(rows[-1]['at']) < now
        out.append({**station, 'as_of': good.fetched_at if good else None, 'stale': stale,
                    'predictions': rows, 'source_url': f"https://tidesandcurrents.noaa.gov/noaatidepredictions.html?id={station['id']}"})
    return {'stations': out, 'datum': 'MLLW', 'units': 'feet', 'timezone': 'America/Los_Angeles'}
