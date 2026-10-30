# Changelog

Versions follow `0.minor.patch` while the app is still changing quickly: a minor version adds features, a patch fixes things. The version is in
`pyproject.toml` and `web/package.json` (a test keeps them equal) and is shown in Settings and `/healthz`. Details and evidence for each change are
in [docs/BUILD_LOG.md](docs/BUILD_LOG.md).

## Unreleased

**Recreation Report paused by ODFW.** ODFW removed the per-zone fishing sections from its Recreation Report page (zone
reports stopped on 2026-10-24; the page now shows only a general weekend summary and the stocking table). The weekly job
now says so ("ODFW has paused the zone fishing sections...") in Settings and the job log instead of "no zone sections
found". The last report we have stays, labelled with its date, and the source shows as stale. Stocking is a separate job and is unaffected.

## 0.10.0

**Database growth fix (upgrade note).** A deployed volume could grow about 1 GB a day, with seven nightly copies on top
(40 GB in a week on a dev copy). USGS gap fills no longer fire on normal reporting lag, and old raw responses, superseded
cached forecasts and gauge readings older than 90 days are pruned nightly before the backup. Nightly copies kept: 3 (was 7).
Settings: `RAW_BODY_KEEP_DAYS` (3), `GAUGE_READING_KEEP_DAYS` (90), `BACKUP_KEEP` (3); 0 keeps everything. **After upgrading a
large instance run once** `docker compose exec holdover python -m app.cli compact` (needs free disk about the database
size, blocks writes while it runs), then delete the old oversized backups. No schema migration.

**Coast & tides (first gate).** NOAA CO-OPS reference-station browsing under Gauges, predicted high/low times in
Pacific time and feet above MLLW, exact saved coverage, retrieval/stale labels and cached offline reads. Five
Oregon instrument locations come from NOAA metadata; no fishing-access or safety claim is made. The server
warms one due station per hourly job and retains the last good response on failure. No new schema, key or dependency.

**Daybreak.** A fourth opt-in light theme with warm paper, dark fir text, pale coastal water, dense light glass,
softer shadows and contrast-tested controls/icons. Fir & Steelhead remains the default. Both are first gates;
marine forecasts, waves/buoys, coastal map layers and outdoor phone qualification remain open.

## 0.9.0

**Seasonal flow context.** River details, Plan and day views show a documented historical median/middle-50% band,
sample/year coverage and an observed-flow dot, with stale/missing labels and cached offline series. Historical
downloads stay disabled until `USGS_API_KEY` is configured. An additive public-cache migration is required;
personal tables and fishing-score weights are unchanged. Full live historical validation remains open.

**Your journal in the planner.** Optional personal rankings use transparent same-water condition comparisons,
including trips without recorded catches. Expandable evidence in Plan, water details and the day view shows
sample counts, captured values/times and recorded lure/setup results. Anonymous and offline journals work with
the existing account isolation. Public scores remain available. No schema migration or new service is required;
the comparison rules are unvalidated heuristics, documented in [journal recommendations](docs/journal-recommendations.md).

**Upgrade notes.** Includes every change in 0.8.0. Startup adds migrations `0009` (fish counts, when upgrading
from 0.6.0) and `0010` (public seasonal cache). Existing personal tables, photos, tiles and manually placed pins
are preserved. No new browser schema migration is added after 0.8.0; upgrades from 0.6.0 also receive the earlier
date/fishery cache migration. Back up the database and photos before upgrading; follow
[operations](docs/operations.md#upgrades). Keep `USGS_API_KEY` unset to deploy with historical downloads disabled;
live flow and the rest of the app continue to work. To enable downloads later, add the key to the production
service environment and follow [seasonal-flow setup](docs/seasonal-flow.md#enable-historical-downloads).
Physical iOS/Android, Pi and authenticated historical-data qualification remain open.

**Ranking reliability.** Slow Map and Plan requests for a previous fishery or zone no longer overwrite the
currently selected results or show an obsolete request error.

## 0.8.0

**Trip preparation.** Resize new journal and gear photos before storage/upload, preserving orientation and transparency. Save offline maps around a trip, another zone's pinned waters or installed Oregon coverage, with detail, exact dates, tile/storage previews and graceful cancellation/quota handling.

**Favorites at a glance.** Saved-water cards bring together source-timed conditions, notices and the three most recent personal trips, including offline entries.

**Area forecasts.** Rivers join scheduled NWS coverage. Cards and rankings share forecasts within 30 km, preferring current data and showing nearby-point distance. Missing area data and dates without a forecast have distinct messages.

**Upgrade notes.** No server schema or browser schema migration is required. Existing photos and saved tiles are preserved; only newly selected photos are resized. Map detail is limited by the installed archive, and storage sizes are estimates. iOS/Android field qualification remains open.

## 0.7.0

**Find waters directly.** Explore waters has Best bets, Rivers and Favorites tabs, statewide name search and direct river markers. River sheets include stored 24-hour and 7-day gauge history. Rankings show evidence coverage and exclude stale flow/forecast inputs.

**A clearer map.** Consistent stocking and river icons, reports above other markers, compact dashed red advisory rings, and a chooser for overlapping pins. Fire names appear on tap instead of repeating around perimeters. Popups stay behind browsing cards. Explore and Plan share card dimensions, with explicit collapse controls and aligned page headers.

**Offline reliability.** Owner-scoped journal snapshots preserve late offline arrivals and deletions, private drafts are cleared safely, day caches distinguish dates and fisheries, and device JSON/CSV exports work offline.

**Upgrade notes.** No new server database migration since 0.6.0. The browser cache upgrade preserves existing journal data. Detailed trip-area offline maps, photo resizing and seasonal flow baselines remain planned. Physical-phone offline qualification is still open.

**Previously unreleased notes.**

**Rivers.** 36 popular rivers across all six zones as waterbodies with their live gauges, flow against each river's own median, NOAA flood status (48 gauges, polled every 2 hours), water quality where a sensor is current, and Willamette Falls fish counts on the rivers above the falls. Settings, Place pins moves a river's pin to where you fish.
Rankings are about 3 times faster.

## 0.6.0

**Everywhere in Oregon.** All six ODFW zones (Willamette, Central, Northwest, Southwest, Northeast, Southeast): waterbodies, pins, gauges, stocking and a
zone pill on the map. Pins come from OpenStreetMap matches and many waters are left unpinned on purpose: admins place them from Settings, **Place pins**.

**A different Map and Plan.** Map is the map plus a "Best bets today" card. Plan looks ahead: the next 7 days, and ODFW's published stocking schedule by month, about a year out.
Forms (Log a trip, Add gear) open as a drawer beside the panel.

**Weekly report per zone.** A briefing built from the data (watch-outs, where to fish, stocking, rivers and reservoirs) ending with ODFW's own words. A local model writes short paragraphs
from those facts and every paragraph is checked against them. Without a model you get the facts.

**More conditions.** Army Corps reservoir levels (Willamette), NOAA flood status, ODF fire danger and wildfire perimeters on the sheet and the map, and a redesigned Gauges page that compares each flow with its own median.
The model's reading of ODFW's report shows as faint, labelled rating badges on the map until you accept or reject it.

**Smaller things.** A 12 or 24 hour clock setting, stocking weeks grouped as coming up and already stocked, only real alerts shown on a waterbody, no glows, hide the side panel, a Legend and zone pill that stay out of the way.

**Behind the scenes.** Stocking schedule and report are fetched once a week (Friday), with a startup catch-up so a new install or a newly enabled zone is not empty. One log line per data job. Per-zone stocking aliases (ODFW reuses
names across zones), with a repair for rows that had been attached to the wrong zone.

**Upgrading from 0.5.0** (`docker compose pull && docker compose up -d`): migrations 0007 and 0008 run automatically and the seed adds the five new zones; the first start then fetches them (about 30 ODFW requests once, then weekly) and
backfills a week of gauge flow, which takes a few minutes. New optional settings: `ENABLED_ZONES` (default all six), `LLM_EXTRACT_MODEL` and `LLM_EXTRACT_TIMEOUT` (a slower model for the weekly report), `LLM_TIMEOUT`. Rehearsed on a database built by 0.5.0:
all stocking history kept, nothing left for review. The map tiles are not in the image: run `scripts/install-basemap.sh` once if the Pi has none.

## 0.5.0

First published version: stocking map, planner, offline journal, accounts, gear, three themes, Water Data API for USGS.
