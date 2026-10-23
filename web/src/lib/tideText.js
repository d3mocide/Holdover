export const pacificDay = value => new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Los_Angeles', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date(value));
export const tideStale = (station, now = Date.now()) => station.stale || !station.as_of ||
  Date.parse(station.as_of) > now || now - Date.parse(station.as_of) > 48 * 3600000 ||
  !station.predictions.length || Date.parse(station.predictions.at(-1).at) < now;
export const tidesOn = (station, date) => (station?.predictions ?? []).filter(row => pacificDay(row.at) === date);
