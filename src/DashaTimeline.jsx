import React,{useState} from 'react';
export default function DashaTimeline({dasha,timezone}){
 const [selected,setSelected]=useState(0);
 if(!dasha)return null;
 const format=v=>new Intl.DateTimeFormat('en-GB',{timeZone:timezone,day:'numeric',month:'short',year:'numeric'}).format(new Date(v));
 const period=dasha.periods[selected];
 return <section className="dasha-timeline"><h3>Vimshottari Dasha</h3><p>At birth: {dasha.birth_lord} · {dasha.balance_years.toFixed(4)} years remaining.</p><p>One Dasha year = {dasha.year_days} days. Display dates: {timezone}.</p><div className="dasha-periods" role="group" aria-label="Select a major period">{dasha.periods.map((p,i)=><button key={p.start} aria-pressed={i===selected} onClick={()=>setSelected(i)}><strong>{p.lord}</strong><span>{format(p.visible_start)} — {format(p.end)}</span></button>)}</div><h4>{period.lord} Antardashas · subperiods</h4><p>Full major period begins {format(period.start)}. The displayed timeline starts at birth.</p><table className="natal-table"><thead><tr><th>Subperiod</th><th>From</th><th>Until</th></tr></thead><tbody>{period.subperiods.map(p=><tr key={p.start}><td>{period.lord} / {p.lord}</td><td>{format(p.visible_start)}</td><td>{format(p.end)}</td></tr>)}</tbody></table><details><summary>Method and limitations</summary><p>{dasha.convention}. {dasha.note}</p><a href={dasha.source} target="_blank" rel="noreferrer">Calculation methodology</a></details></section>
}
