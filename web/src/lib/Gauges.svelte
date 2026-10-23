<script>
  import { api, TREND, localDay } from './api.js';
  import { asOf } from './clock.svelte.js';
  import PageHeader from './PageHeader.svelte';
  import { floodShort, floodElevated } from './floodText.js';
  import ZonePicker from './ZonePicker.svelte';
  import Tides from './Tides.svelte';
  import { SORTS, sortGauges, medianText, unusual, qualityReadings, readingStale, gaugeStale } from './gaugeText.js';
  let { zone = 'willamette', zones = [], onzone = () => {} } = $props();
  let gauges = $state([]);
  let note = $state('');
  let error = $state('');
  let sort = $state('name');
  $effect(() => { const z = zone; error = ''; api.gauges(z).then((r) => { gauges = r.gauges; note = r.note; }).catch((e) => (error = e.message)); });
  const sorted = $derived(sortGauges(gauges, sort));
</script>
<div class="page" tabindex="0" role="region" aria-label="Gauges">
  <PageHeader icon="gauge" title="Gauges" color="var(--gauge)" description={note || 'USGS values are provisional.'} />
  {#if error}<p role="alert">Couldn't load gauges ({error}).</p>{/if}
  <ZonePicker {zones} {zone} {onzone} />
  <a class="btn" href="#coast-tides">Coast &amp; tides</a>
  <div class="chips" role="group" aria-label="Sort gauges">
    {#each SORTS as [k, label]}<button class="chip" aria-pressed={sort === k} onclick={() => (sort = k)}>{label}</button>{/each}
  </div>
  <ul>
    {#each sorted as g (g.id)}
      <li class="card">
        <h2 title={`USGS ${g.site_no}`}>{g.name}</h2>
        <div class="flow">
          <span class="num mono">{g.values.discharge_cfs ? Math.round(g.values.discharge_cfs.value).toLocaleString() : '—'}</span>
          <span class="unit">cfs</span>
          {#if g.trend}<span class="trend small">{TREND[g.trend]}</span>{/if}
        </div>
        {#if medianText(g.vs_median_pct)}<p class="line mono" class:flag={unusual(g.vs_median_pct)}>{medianText(g.vs_median_pct)} · recent 7 days</p>{/if}
        {#each [['gage_height_ft', 'Gauge height', 'ft'], ['water_temp_f', 'Water temperature', '°F']] as [key, label, unit]}
          {#if g.values[key]}<p class="small quiet">{label}: {g.values[key].value} {unit} · {asOf(g.values[key].observed_at)}{readingStale(g.values[key]) ? `, ${localDay(g.values[key].observed_at)} · Stale` : ''}</p>{/if}
        {/each}
        {#each qualityReadings(g) as reading}<p class="small quiet">{reading.text} · {asOf(reading.observed_at)}{readingStale(reading) ? `, ${localDay(reading.observed_at)} · Stale` : ''}</p>{/each}
        {#if g.flood}<p class="small noaa" class:warn={floodElevated(g.flood)}>{floodShort(g.flood)}</p>{/if}
        <p class="foot quiet">{asOf(g.values.discharge_cfs?.observed_at ?? g.as_of)}{#if gaugeStale(g)} <b class="stale">Stale</b>{/if}</p>
      </li>
    {/each}
  </ul>
  <Tides />
</div>
<style>
  .page { display: flex; flex-direction: column; gap: 10px; padding: 16px 16px 28px; height: 100%; overflow-y: auto; }
  .chips { display: flex; gap: 6px; flex-wrap: wrap; margin-bottom: 12px; }
  .chip { padding: 0 12px; min-height: 44px; font-size: 13px; }
  ul { list-style: none; padding: 0; margin: 0; display: grid; grid-template-columns: repeat(auto-fill, minmax(250px, 1fr)); gap: 10px; }
  .card { display: flex; flex-direction: column; gap: 2px; }
  h2 { font-size: 14.5px; font-weight: 500; line-height: 1.3; margin: 0 0 6px; }
  .flow { display: flex; align-items: baseline; gap: 6px; }
  .num { font-size: 30px; font-weight: 600; letter-spacing: -0.02em; line-height: 1.1; }
  .unit { font-size: 13px; color: var(--text-quiet); }
  .trend { margin-left: auto; color: var(--text-quiet); }
  .line { margin: 2px 0 0; font-size: 13px; color: var(--text-quiet); display: flex; flex-wrap: wrap; gap: 0 8px; }
  .flag { color: var(--accent); font-weight: 600; }
  .small { font-size: 12.5px; margin: 2px 0 0; } .noaa { color: var(--text-quiet); } .warn { color: var(--accent); font-weight: 500; }
  .foot { margin: 6px 0 0; font-size: 12px; }
  .stale { color: var(--accent); border: 1px solid var(--accent); border-radius: 999px; padding: 0 8px; font-size: 11px; font-weight: 500; margin-left: 4px; }
</style>
