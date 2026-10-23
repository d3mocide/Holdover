import copy
import json
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.models import RawFetch
from app.sources import tides
from app.tide_stations import STATIONS
from conftest import FIX


def fixture():
    return (FIX / 'tides/southbeach.json').read_bytes()


def test_real_station_provenance_and_prediction_times():
    metadata = json.loads((FIX / 'tides/stations.json').read_bytes())['stations']
    assert STATIONS == [{key: s[key] for key in ('id', 'name', 'lat', 'lng')} for s in metadata]
    assert all(s['state'] == 'OR' and s['type'] == 'R' for s in metadata)
    rows = tides.parse(fixture())
    assert rows[0] == {'at': '2026-10-22T04:38:00+00:00', 'height_ft': 6.535, 'kind': 'H'}
    assert len(rows) > 20 and rows == sorted(rows, key=lambda row: row['at'])


@pytest.mark.parametrize('body', [b'{}', b'[]', b'{"error":{"message":"bad station"}}', b'{"predictions":[]}', b'broken'])
def test_schema_errors_are_not_empty_fresh_predictions(body):
    with pytest.raises(ValueError): tides.parse(body)


def test_validation_nonfinite_conflicts_and_missing_days():
    data = json.loads(fixture())
    for patch in ({'v': 'NaN'}, {'type': 'X'}, {'t': 'bad date'}):
        bad = copy.deepcopy(data); bad['predictions'][0].update(patch)
        with pytest.raises(ValueError): tides.parse(json.dumps(bad))
    bad = copy.deepcopy(data); row = dict(bad['predictions'][0]); row['v'] = '999'; bad['predictions'].append(row)
    with pytest.raises(ValueError): tides.parse(json.dumps(bad))
    with pytest.raises(ValueError): tides.parse(json.dumps({'predictions': [data['predictions'][0], data['predictions'][-1]]}))


def test_raw_first_bounded_job_backoff_and_last_good(session, monkeypatch):
    now = datetime(2026, 10, 22, 12, tzinfo=timezone.utc)
    data = json.loads(fixture()); data['predictions'] = [r for r in data['predictions'] if r['t'] < '2026-10-29']
    body = json.dumps(data).encode()
    original = tides.parse
    def parse(raw_body):
        row = session.scalar(select(RawFetch).order_by(RawFetch.id.desc()))
        assert row.body == raw_body and row.parse_ok is None
        return original(raw_body)
    monkeypatch.setattr(tides, 'parse', parse)
    calls = []
    def fetch(url):
        calls.append(url)
        assert 'time_zone=gmt' in url and 'datum=MLLW' in url and 'application=Holdover' in url
        return 200, body
    assert tides.run_job(session, fetch, now)['ok'] and len(calls) == 1
    # Make the other stations current without fetching them; test only the first station's retry.
    for station in STATIONS[1:]:
        from app.http import store_fetch
        raw, _ = store_fetch(session, tides.SOURCE, f"{tides.BASE}?station={station['id']}&synthetic=1", 200, body)
        raw.parse_ok = 1
    session.commit()
    monkeypatch.setattr(tides, 'parse', original)
    assert 'skipped' in tides.run_job(session, fetch, datetime.now(timezone.utc))
    future = datetime.now(timezone.utc) + timedelta(hours=25)
    result = tides.run_job(session, lambda url: (503, b'busy'), future)
    assert not result['ok']
    saved = next(s for s in tides.cached(session, future)['stations'] if s['id'] == result['station'])
    assert saved['stale'] and saved['predictions'] and saved['as_of']
    assert 'skipped' in tides.run_job(session, fetch, datetime.now(timezone.utc))


def test_public_cache_api_does_not_fetch_and_marks_missing(session, monkeypatch):
    from app.main import app
    monkeypatch.setattr(tides, 'http_fetch', lambda *args: pytest.fail('request-time upstream fetch'))
    r = TestClient(app).get('/api/coast/tides')
    assert r.status_code == 200
    data = r.json()
    assert len(data['stations']) == 5 and data['datum'] == 'MLLW'
    assert all(s['stale'] and not s['predictions'] for s in data['stations'])


def test_source_health_does_not_hide_unwarmed_stations(session):
    from app.http import store_fetch
    from app.scheduler import source_status
    raw, _ = store_fetch(session, tides.SOURCE, f"{tides.BASE}?station={STATIONS[0]['id']}&fixture=1", 200, fixture())
    raw.parse_ok = 1
    session.commit()
    status = source_status()[tides.SOURCE]
    assert status['last_success'] and status['stale'] and status['pending_stations'] == 4
