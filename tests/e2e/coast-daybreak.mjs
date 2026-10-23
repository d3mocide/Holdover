// Explicit synthetic prediction responses on a disposable fixture; never use a personal instance.
import { chromium } from 'playwright-core';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
const base = process.env.BASE_URL ?? 'http://localhost:8063';
const shots = process.env.SHOTS ?? '/tmp/holdover-coast-shots';
await fs.mkdir(shots, { recursive: true });
const axe = await fs.readFile('node_modules/axe-core/axe.min.js', 'utf8');
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM, args: ['--no-sandbox', '--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
let scans = 0;
const nav = (p, name) => p.getByRole('button', { name, exact: true }).first().click();
try {
  for (const [size, width, height] of [['phone',393,852],['tablet',768,1024],['desktop',1440,900]]) {
    const ctx = await browser.newContext({ viewport: { width, height } }), p = await ctx.newPage();
    let variant = 'ready';
    const at = new Date(), day = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Los_Angeles' }).format(at);
    // Fixed UTC offset in fixture data only; timestamp labels are checked using Intl's Pacific timezone.
    const observation = `${day}T18:30:00+00:00`;
    const station = { id:'9435380', name:'Southbeach', lat:44.6254, lng:-124.0433, as_of:at.toISOString(), stale:false,
      source_url:'https://tidesandcurrents.noaa.gov/noaatidepredictions.html?id=9435380', predictions:[{ at:observation,kind:'H',height_ft:6.535 }, { at:new Date(at.getTime()+86400000).toISOString(),kind:'L',height_ft:1.2 }] };
    await ctx.route('**/api/coast/tides', route => route.fulfill({ json: { stations:[{...station,
      stale:variant==='stale', predictions:variant==='missing'?[]:station.predictions}],datum:'MLLW',units:'feet',timezone:'America/Los_Angeles' } }));
    await p.goto(base); await p.evaluate(() => navigator.serviceWorker.ready); await p.reload();
    for (const [theme,label] of [['fir','Fir & Steelhead'],['redband','Redband'],['nightbite','Night Bite'],['daybreak','Daybreak']]) {
      await nav(p,'Settings'); await p.getByRole('radio',{name:label,exact:true}).check();
      for (const state of ['ready','stale','missing']) {
        variant=state; await p.reload(); await nav(p,'Gauges');
        const card=p.getByRole('region',{name:'Coast and tides',exact:true});
        await card.getByLabel('NOAA tide station').waitFor(); await card.scrollIntoViewIfNeeded();
        assert.equal(await p.evaluate(() => document.documentElement.dataset.theme),theme);
        if(state==='missing') await card.getByText(/No saved predictions for this station and date/).waitFor();
        else { await card.getByRole('cell',{name:'6.54',exact:true}).waitFor(); await card.getByRole('rowheader',{name:'High',exact:true}).waitFor(); }
        if(state==='stale') await card.getByText(/Stale or missing/).waitFor();
        if(state==='ready') assert.equal(await card.getByText(/Stale or missing/).count(),0);
        for (const label of ['NOAA tide station','Tide date (Pacific)']) assert.ok((await card.getByLabel(label).boundingBox()).height>=44);
        await p.evaluate(axe); assert.deepEqual(await p.evaluate(async()=> (await axe.run()).violations.map(v=>({id:v.id,nodes:v.nodes.map(n=>n.target)}))),[]);
        assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
        await p.screenshot({path:`${shots}/${size}-${theme}-${state}.png`}); scans++;
      }
    }
    variant='ready'; await p.reload(); await nav(p,'Gauges');
    await p.getByRole('cell',{name:'6.54',exact:true}).waitFor();
    await ctx.unrouteAll({behavior:'wait'}); await ctx.setOffline(true); await p.reload(); await nav(p,'Gauges');
    await p.getByRole('cell',{name:'6.54',exact:true}).waitFor();
    assert.equal(await p.evaluate(()=>document.documentElement.dataset.theme),'daybreak');
    console.log(`PASS ${size}: cached tides and Daybreak preference survive airplane-mode reload`);
    await ctx.close();
  }
  console.log(`PASS ${scans} coast/theme axe scans, four themes, three sizes, ready/stale/missing states`);
} finally { await browser.close(); }
