import React,{useEffect,useRef,useState} from 'react';
import {Volume2,VolumeX,Lightbulb,MoveHorizontal,ZoomIn,X,ArrowUpRight,RotateCcw} from 'lucide-react';
import {drawCards} from './domain';
import './studio.css';

export default function Studio({motion,onChat,onTarot,onProfile}){
 const stage=useRef(),audio=useRef(),sequence=useRef(),target=useRef({x:0,y:0}),position=useRef({x:0,y:0});
 const [lit,setLit]=useState(true),[playing,setPlaying]=useState(false),[near,setNear]=useState(false),[card,setCard]=useState(null),[hint,setHint]=useState('Move around. Make yourself at home.'),[reduced,setReduced]=useState(false);
 useEffect(()=>{const mq=matchMedia('(prefers-reduced-motion: reduce)');setReduced(mq.matches);const change=()=>setReduced(mq.matches);mq.addEventListener('change',change);return()=>mq.removeEventListener('change',change)},[]);
 const animate=motion&&!reduced;
 useEffect(()=>{let frame;const tick=()=>{position.current.x+=(target.current.x-position.current.x)*.06;position.current.y+=(target.current.y-position.current.y)*.06;stage.current?.style.setProperty('--look-x',animate?position.current.x.toFixed(3):'0');stage.current?.style.setProperty('--look-y',animate?position.current.y.toFixed(3):'0');frame=requestAnimationFrame(tick)};if(animate)tick();else{stage.current?.style.setProperty('--look-x','0');stage.current?.style.setProperty('--look-y','0')}return()=>cancelAnimationFrame(frame)},[animate]);
 useEffect(()=>{return()=>{clearInterval(sequence.current);audio.current?.close()}},[]);
 useEffect(()=>{if(!card)return;const handle=e=>{if(e.key==='Escape')setCard(null)};window.addEventListener('keydown',handle);return()=>window.removeEventListener('keydown',handle)},[card]);
 function sound(){
  if(playing){clearInterval(sequence.current);audio.current?.suspend();setPlaying(false);setHint('Record paused. Your thoughts have the floor.');return}
  const Context=window.AudioContext||window.webkitAudioContext;if(!Context){setHint('Audio is unavailable in this browser.');return}
  try{if(!audio.current)audio.current=new Context();audio.current.resume();const ctx=audio.current;let beat=0;
  const note=(freq,length,type,volume)=>{const osc=ctx.createOscillator(),gain=ctx.createGain();osc.type=type;osc.frequency.value=freq;gain.gain.setValueAtTime(.0001,ctx.currentTime);gain.gain.exponentialRampToValueAtTime(volume,ctx.currentTime+.012);gain.gain.exponentialRampToValueAtTime(.0001,ctx.currentTime+length);osc.connect(gain);gain.connect(ctx.destination);osc.start();osc.stop(ctx.currentTime+length+.02)};
  const step=()=>{if(document.hidden)return;const notes=[82.41,0,82.41,110,0,123.47,0,98];if(notes[beat%8])note(notes[beat%8],.2,'triangle',.12);if(beat%4===0)note(52,.12,'sine',.15);if(beat%4===2)note(220,.045,'triangle',.025);beat++};step();sequence.current=setInterval(step,180);setPlaying(true);setHint('Original synth groove playing. Tap the record to pause.');}catch{setHint('Audio could not start. Try again.');}
 }
 function draw(){setCard(drawCards()[0]);setHint('A card for the moment. Turn it into a question.');}
 function move(e){if(e.pointerType!=='mouse'||!animate)return;const r=e.currentTarget.getBoundingClientRect();target.current={x:((e.clientX-r.left)/r.width-.5)*2,y:((e.clientY-r.top)/r.height-.5)*2}}
 return <section className={`living-studio ${lit?'lights-on':'lights-off'} ${playing?'record-playing':''} ${near?'lean-in':''} ${!animate?'no-motion':''}`} aria-label="Rhea’s interactive studio">
  <div className="studio-topline"><span><i/> RHEA’S PLACE · EAST LONDON</span><div><button onClick={()=>{setNear(n=>!n)}} aria-pressed={near}><ZoomIn size={14}/>{near?'Step back':'Lean in'}</button><button onClick={()=>{target.current={x:0,y:0};setNear(false)}} aria-label="Reset viewpoint"><RotateCcw size={14}/></button></div></div>
  <div ref={stage} className="studio-viewport" onPointerMove={move} onPointerLeave={()=>{target.current={x:0,y:0}}}>
   <div className="room-camera">
    <div className="room-wall depth-back"><div className="wall-panelling"/><div className="window"><div className="window-sky"/><div className="city"><i/><i/><i/><i/><i/><i/><i/></div><div className="window-cross"/><div className="rain"/><span className="window-moon"/></div><div className="wall-print"><span>GOOD<br/>THINGS<br/><em>TAKE<br/>GUTS.</em></span></div><div className="wall-shelf"><i/><i/><i/><span>✳</span></div></div>
    <div className="room-floor"/><div className="light-pool"/>
    <button className="hanging-light depth-mid object" aria-label={lit?'Dim the studio lamp':'Turn on the studio lamp'} aria-pressed={lit} onClick={()=>{setLit(v=>!v);setHint(lit?'Lights low. Same sharp questions.':'A little warmth changes the whole room.')}}><span className="lamp-cord"/><span className="lamp-shade"/><span className="lamp-bulb"/><span className="object-label">{lit?'Dim the light':'Lights on'}</span></button>
    <div className="rhea-shadow"/>
    <button className="rhea-person depth-character object" onClick={onChat} aria-label="Talk to Rhea"><img src="/art/rhea/character-reference-v3.png" alt="Rhea with clear glasses, dark wavy hair and a chartreuse jacket"/><span className="object-label">Go on. I’m listening.</span></button>
    <div className="table depth-table"><div className="table-top"/><div className="table-edge"/><div className="table-leg leg-left"/><div className="table-leg leg-right"/><div className="table-runner"/></div>
    <button className="crystal-prop depth-front object" aria-label="Explore your birth profile" onClick={onProfile}><span className="crystal-glow"/><img src="/art/rhea/crystal.png" alt="Crystal sphere"/><span className="object-label">Your cosmic coordinates</span></button>
    <button className="record-prop depth-front object" aria-label={playing?'Pause studio groove':'Play studio groove'} aria-pressed={playing} onClick={sound}><div className="record-lid"/><div className="record-base"><div className="vinyl"><span>RHEA<br/>SIDE A</span></div><div className="tonearm"/><i className="record-knob"/><i className="record-led"/></div><span className="object-label">{playing?'Pause the groove':'Play a little funk'}</span></button>
    <button className="desk-cards depth-near object" aria-label="Draw a card on the desk" onClick={draw}><i>✦</i><i>☾</i><i>✳</i><span className="object-label">Pick a card</span></button>
    <div className="tea-prop depth-front" aria-hidden="true"><i className="tea-steam"/><span>R</span></div>
    <div className="foreground-plant depth-near" aria-hidden="true">{Array.from({length:8},(_,i)=><i key={i} style={{'--leaf':i}}/>)}</div>
    <div className="dust" aria-hidden="true">{Array.from({length:12},(_,i)=><i key={i} style={{left:`${10+i*7}%`,top:`${15+(i*13)%65}%`,animationDelay:`-${i*.8}s`}}/>)}</div>
   </div>
   {card&&<div className="desk-reading" role="region" aria-label="Your desk card"><button className="reading-close" aria-label="Put card down" onClick={()=>setCard(null)}><X size={18}/></button><div className="lifted-card">{card.image?<img src={`/art/rhea/tarot-${card.image}.png`} alt=""/>:<span>{card.symbol}</span>}<strong>{card.name}</strong></div><div className="desk-reading-copy"><small>YOUR CARD FOR THIS MOMENT</small><h3>{card.theme}</h3><p>{card.reading}</p><button onClick={onTarot}>Explore a three-card spread <ArrowUpRight size={15}/></button><button className="draw-again" onClick={draw}>Draw another</button><small>Reflection, not a prediction.</small></div></div>}
  </div>
  <div className="studio-bottom"><div className="studio-status" role="status">{hint}</div><div className="studio-controls"><button onClick={sound} aria-pressed={playing}>{playing?<Volume2 size={15}/>:<VolumeX size={15}/>} {playing?'Sound on':'Sound off'}</button><button onClick={()=>setLit(l=>!l)} aria-pressed={lit}><Lightbulb size={15}/>{lit?'Warm':'Low'}</button><span className="view-controls"><button aria-label="Look left" disabled={!animate} onClick={()=>target.current={x:-1,y:0}}>‹</button><MoveHorizontal size={16}/><button aria-label="Look right" disabled={!animate} onClick={()=>target.current={x:1,y:0}}>›</button></span></div></div>
 </section>
}
