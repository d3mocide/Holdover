# NOAA CO-OPS fixtures

Captured 2026-10-22 using the documented API and an identifying Holdover User-Agent.

- `stations.json` is an exact five-record subset of the response from
  `https://api.tidesandcurrents.noaa.gov/mdapi/prod/webapi/stations.json?type=tidepredictions`.
  IDs: 9431647, 9432780, 9435380, 9437540, 9439040. All are Oregon reference stations (`type=R`).
  The complete raw response was saved before JSON parsing, then retained at
  `/tmp/holdover-coops-stations-20261022.json`; unrelated station records are omitted here to keep the fixture small.
  Names and instrument coordinates in `app/tide_stations.py` are copied from these records.
- `southbeach.json` is the unmodified high/low prediction body for station 9435380:
  `https://api.tidesandcurrents.noaa.gov/api/prod/datagetter?product=predictions&application=Holdover&begin_date=20261022&end_date=20261029&datum=MLLW&station=9435380&time_zone=gmt&units=english&interval=hilo&format=json`.
  UTC timestamps; feet above MLLW. Predictions, not observations.

See `docs/sources.md` for access policy and `tests/e2e/coast-daybreak.mjs` for separately labelled synthetic
browser fixtures. Never install synthetic predictions into a real data volume.
