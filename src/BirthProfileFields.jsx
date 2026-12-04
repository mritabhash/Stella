import React,{useEffect,useRef,useState} from 'react';

export default function BirthProfileFields(){
 const [term,setTerm]=useState(''),[selected,setSelected]=useState(null),[places,setPlaces]=useState([]),[status,setStatus]=useState('');
 const [precision,setPrecision]=useState('exact');
 const input=useRef(null);
 useEffect(()=>{
  const form=input.current.form;
  const reset=()=>{setTerm('');setSelected(null);setPrecision('exact');setPlaces([]);setStatus('')};
  form.addEventListener('reset',reset);return ()=>form.removeEventListener('reset',reset);
 },[]);
 useEffect(()=>{input.current.setCustomValidity(selected?'':'Choose a birthplace from the search results.')},[term,selected]);
 useEffect(()=>{
  if(selected || term.trim().length<2){setPlaces([]);setStatus('');return}
  const controller=new AbortController();
  const timer=setTimeout(async()=>{
   setStatus('Searching…');
   try{
    const response=await fetch('/api/characters/stella/places?q='+encodeURIComponent(term),{signal:controller.signal});
    if(!response.ok)throw Error();
    const result=await response.json();
    if(!controller.signal.aborted){setPlaces(result.places);setStatus(result.places.length?'Choose a matching place.':'No matching place. Try another spelling or a nearby settlement.')}
   }catch{if(!controller.signal.aborted)setStatus('Place search unavailable. Please try again.')}
  },220);
  return ()=>{controller.abort();clearTimeout(timer)};
 },[term,selected]);
 const choose=place=>{setSelected(place);setTerm([place.name,place.region,place.country].filter(Boolean).join(', '))};
 return <>
  <label>Relationship (optional)<select name="relationship" defaultValue="">
   <option value="">Unspecified</option>
   {['self','mother','father','partner','sister','brother','child'].map(r=><option key={r} value={r}>{r}</option>)}
  </select></label>
  <label>Birth time accuracy<select name="time_precision" value={precision} onChange={e=>setPrecision(e.target.value)}>
   <option value="exact">Recorded time</option><option value="approximate">Approximate time</option><option value="range">Time range</option><option value="unknown">Unknown</option>
  </select></label>
  {precision!=='unknown'&&<label>{precision==='range'?'From (local time)':'Birth time (local)'}<input type="time" name="time" required/></label>}
  {precision==='range'&&<label>Until (local time)<input type="time" name="time_end" required/></label>}
  {precision==='exact'&&<label>Repeated clock time<select name="fold" defaultValue=""><option value="">Ask if ambiguous</option><option value="0">First occurrence</option><option value="1">Second occurrence</option></select></label>}
  <label>Birthplace<input ref={input} value={term} onChange={e=>{setSelected(null);setPlaces([]);setTerm(e.target.value)}} name="place" required placeholder="City or town, optional country" maxLength="150" autoComplete="off"/></label>
  {selected&&<><input type="hidden" name="place_id" value={selected.id}/><small>{selected.zone} · GeoNames</small></>}
  <small role="status">{status}</small>
  {!!places.length&&<ul style={{maxHeight:175,overflowY:'auto',paddingInlineStart:0,listStyle:'none'}}>{places.map(p=><li key={p.id}><button type="button" onClick={()=>choose(p)}>{p.name} · {[p.region,p.country].filter(Boolean).join(', ')}</button></li>)}</ul>}
 </>;
}
