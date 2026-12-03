import React, {useState} from 'react';
import {compareTransits} from './transits';

export default function TransitReport({chart}) {
  const [date, setDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [time, setTime] = useState('12:00');
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  async function calculate(event) {
    event.preventDefault();
    setBusy(true);
    setError('');
    setResult(null);
    try {
      const response = await fetch('/api/characters/stella/charts/natal', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({...chart.location, timezone: 'UTC', date, time})
      });
      if (!response.ok) throw new Error('The calculation service could not calculate this transit. Check the date and try again.');
      const transit = await response.json();
      setResult({instant: transit.utc_time, rows: compareTransits(chart, transit)});
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return <section className="dasha-timeline">
    <h3>Planetary transits</h3>
    <p>Compare the sky at a chosen instant with your birth chart. House numbers follow your natal ascendant. Separation measures the shorter arc from each planet’s birth position.</p>
    <form onSubmit={calculate}>
      <fieldset disabled={busy} style={{border:0,padding:0}}>
        <label>Transit date (UTC)<input required type="date" min="1900-01-01" max="2100-12-31" value={date} onChange={e=>{setDate(e.target.value);setResult(null)}}/></label>
        <label>Transit time (UTC)<input required type="time" value={time} onChange={e=>{setTime(e.target.value);setResult(null)}}/></label>
        <button className="workbench-action">{busy?'Calculating…':'Compare transits'}</button>
      </fieldset>
    </form>
    {error && <p role="alert">{error}</p>}
    {result && <div aria-live="polite" style={{overflowX:'auto'}}>
      <h4>{result.instant.slice(0,10)} · {result.instant.slice(11,16)} UTC</h4>
      <table className="natal-table"><thead><tr>{['Planet','At birth','In transit','Natal house','Separation','Motion'].map(label=><th key={label}>{label}</th>)}</tr></thead>
      <tbody>{result.rows.map(({name,birth,position,natalHouse,separation})=><tr key={name}>
        <td>{name}</td><td>{birth.sign} {birth.degree.toFixed(2)}°</td><td>{position.sign} {position.degree.toFixed(2)}°</td>
        <td>{natalHouse}</td><td>{separation.toFixed(2)}°</td><td>{position.retrograde?'Retrograde':'Direct'}</td>
      </tr>)}</tbody></table>
    </div>}
  </section>;
}
