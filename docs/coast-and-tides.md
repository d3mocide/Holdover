# Coast & tides: first Phase 12 gate

Open Gauges and use **Coast & tides** to reach five Oregon NOAA CO-OPS reference stations. Select a station and
Pacific date. The table shows predicted high/low times with PST/PDT and feet above mean lower low water (MLLW),
retrieval time, the exact saved prediction window and missing/stale labels. It is not observed water level,
tidal-current timing, weather/surge forecast, a bar-crossing judgment or a fishing-access claim. Official NOAA
and ODFW links remain visible. The fishing score and LLM inputs are unchanged.

Station coordinates/names come from NOAA's captured metadata, not geocoding. The five-record extracted fixture
and its original request are documented in `tests/fixtures/tides/README.md`; reuse terms/robots/API limits are
recorded in [sources.md](sources.md). Station selection is fixed to Port Orford, Charleston, Southbeach, Garibaldi
and Astoria (Tongue Point). Other coastal locations may have different tides, so no automatic waterbody mapping
is made. These are instrument locations, not fishing pins.

## Fetching and cache behavior

The hourly scheduler considers one due station per job, warming all five over its first few hours. Successful
stations refresh after 24 hours; failed attempts defer that station for six hours. The operator command
`python -m app.cli tides` runs one bounded due job. Each request asks for seven UTC calendar days of high/low
predictions with explicit feet/MLLW/GMT parameters and identifying application/User-Agent. The Pacific display
can include partial first/last dates; the exact saved times are shown rather than promising full local days.

Raw responses go into append-only `raw_fetch` before parsing. Malformed, conflicting, nonfinite, out-of-window,
missing-day or incomplete responses are rejected. A failed refresh leaves the last good body/retrieval time
available and marks its station stale. Cache age beyond 48 hours, future retrieval time or expired predictions
also marks it stale. No new database table, migration, personal sync schema, key, dependency or paid service is
required. `/api/coast/tides` reads stored data only; opening the UI never polls NOAA.

The service worker uses network-first reads with a cache fallback for this public endpoint. After loading it
online, the station list and stored predictions work on an airplane-mode reload; freshness ages locally. An
uncached date gets a missing-predictions message. This does not prepare tide data through the inland trip-area
offline dialog. Marine forecasts, waves/buoys, coastal map layers and verified access locations are follow-up
work, not implied by this first gate. See [ROADMAP.md](ROADMAP.md) for status and [BUILD_LOG.md](BUILD_LOG.md)
for verification evidence and physical/live limitations.
