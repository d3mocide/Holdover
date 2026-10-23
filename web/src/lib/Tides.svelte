<script>
  import { onMount } from 'svelte';
  import { api } from './api.js';
  import { asOf, clock } from './clock.svelte.js';
  import { pacificDay, tideStale, tidesOn } from './tideText.js';
  let stations = $state([]), selected = $state(''), day = $state(pacificDay(Date.now())), error = $state(''), now = $state(Date.now());
  onMount(() => {
    let active = true;
    api.tides().then(data => { if (active) { stations = data.stations; selected = stations[0]?.id ?? ''; } }).catch(e => { if (active) error = e.message; });
    const timer = setInterval(() => { now = Date.now(); }, 60000);
    return () => { active = false; clearInterval(timer); };
  });
  const station = $derived(stations.find(s => s.id === selected));
  const rows = $derived(tidesOn(station, day));
  const time = value => new Intl.DateTimeFormat(undefined, { timeZone: 'America/Los_Angeles', hour: 'numeric', minute: '2-digit', timeZoneName: 'short', hour12: clock.mode !== '24' }).format(new Date(value));
</script>
<section id="coast-tides" class="card tides" aria-label="Coast and tides" tabindex="-1">
  <h2>Coast &amp; tides</h2>
  <p class="quiet">NOAA CO-OPS predicted high and low tides at five Oregon reference stations. Heights are feet above mean lower low water (MLLW); times use Pacific time.</p>
  {#if error}<p role="status">No saved tide predictions available ({error}). Connect to load them.</p>{/if}
  {#if stations.length}
    <label>NOAA tide station<select bind:value={selected}>{#each stations as s}<option value={s.id}>{s.name}</option>{/each}</select></label>
    <label>Tide date (Pacific)<input type="date" bind:value={day} /></label>
    {#if station}
      <p class="quiet">NOAA station {station.id} · instrument location, not a fishing access point.</p>
      <p class="quiet">{station.as_of ? `Predictions retrieved ${new Date(station.as_of).toLocaleDateString()} ${asOf(station.as_of)}` : 'Predictions not downloaded yet.'}{tideStale(station, now) ? ' · Stale or missing' : ''}</p>
      {#if station.predictions.length}<p class="quiet">Saved prediction times: {pacificDay(station.predictions[0].at)} {time(station.predictions[0].at)} to {pacificDay(station.predictions.at(-1).at)} {time(station.predictions.at(-1).at)}.</p>{/if}
      {#if rows.length}<table><caption>Predicted tides for {day}</caption><thead><tr><th scope="col">Tide</th><th scope="col">Pacific time</th><th scope="col">Feet MLLW</th></tr></thead><tbody>{#each rows as row}<tr><th scope="row">{row.kind === 'H' ? 'High' : 'Low'}</th><td>{time(row.at)}</td><td class="mono">{row.height_ft.toFixed(2)}</td></tr>{/each}</tbody></table>
      {:else}<p role="status">No saved predictions for this station and date. The server gradually caches the next seven days.</p>{/if}
      <a href={station.source_url} target="_blank" rel="noopener">Official NOAA station predictions</a>
    {/if}
  {:else if !error}<p role="status">Loading coast stations…</p>{/if}
  <p class="quiet">Predictions are not observed water levels or tidal currents. They do not establish safe bar crossings, beach access or fishing conditions.</p>
  <a href="https://myodfw.com/fishing/oregon-fishing-regulations" target="_blank" rel="noopener">Check official ODFW regulations</a>
</section>
<style>
  .tides{display:flex;flex-direction:column;gap:12px;} h2{font-size:18px;} p{margin:0;font-size:13px;}
  table{width:100%;border-collapse:collapse;font-size:13px;} caption{text-align:left;margin-bottom:8px;}
  td,th{text-align:left;padding:10px 4px;border-bottom:1px solid var(--hair);}
  a{display:flex;align-items:center;min-height:44px;font-size:13px;} label{margin:0;}
</style>
