import React,{useEffect,useRef,useState} from 'react';
import {Home,Layers,BookOpen,Compass,Settings,ArrowDown,ArrowUpRight,Pause,Play} from 'lucide-react';
import './collage.css';

const art='/art/stella-collage/';
const readings=[
 {name:'Daily reading',line:'A little perspective for today.',prompt:'Help me reflect on what needs my attention today.',symbol:0},
 {name:'Year ahead',line:'Make room for what comes next.',prompt:'Help me reflect on the year ahead, without predicting my future.',symbol:1},
 {name:'Career & purpose',line:'Consider your next chapter.',prompt:'I’m thinking about my next career move.',symbol:2},
 {name:'Love & relationships',line:'Give your feelings some space.',prompt:'How can I find more clarity in my relationships?',symbol:3},
];
export function goToReadings(){const el=document.getElementById('stella-story');if(el){const staticMode=el.classList.contains('book-static');const target=staticMode?document.getElementById('reading-table').getBoundingClientRect().top+window.scrollY:el.offsetTop+el.offsetHeight-window.innerHeight;window.scrollTo({top:target,behavior:'auto'})}}
export function BookNavigation({home,onHome,onReadings,onJournal,onExplore,onSettings}){
 return <><a className="book-skip" href={home?'#stella-welcome':'#conversation'}>Skip to content</a><header className="book-nav" aria-label="Stella navigation"><button className="book-wordmark" onClick={onHome} aria-label="Stella home">Stella<span>✧</span></button><nav className="paper-nav" aria-label="Main navigation"><button onClick={onHome} aria-current={home?'page':undefined}><Home/><span>Home</span></button><button onClick={onReadings}><Layers/><span>Readings</span></button><button onClick={onJournal}><BookOpen/><span>Journal</span></button><button onClick={onExplore}><Compass/><span>Panjika</span></button><button className="book-settings" onClick={onSettings} aria-label="Settings and privacy"><Settings/></button></nav></header></>
}
export default function CollageHome({motion,name,onSend,onChat,onProfiles,onAbout,onPause}){
 const root=useRef(),frame=useRef();const [reduced,setReduced]=useState(false),[chapter,setChapter]=useState(0);
 const isStatic=!motion||reduced;
 useEffect(()=>{const media=matchMedia('(prefers-reduced-motion: reduce)');const change=()=>setReduced(media.matches);change();media.addEventListener('change',change);return()=>media.removeEventListener('change',change)},[]);
 useEffect(()=>{let raf=0;const update=()=>{raf=0;if(!root.current)return;const box=root.current.getBoundingClientRect();const range=root.current.offsetHeight-window.innerHeight;const p=isStatic?0:Math.max(0,Math.min(1,-box.top/Math.max(1,range)));frame.current?.style.setProperty('--progress',p.toFixed(4));setChapter(p>.52?1:0)};const schedule=()=>{if(!raf)raf=requestAnimationFrame(update)};update();window.addEventListener('scroll',schedule,{passive:true});window.addEventListener('resize',schedule);return()=>{cancelAnimationFrame(raf);window.removeEventListener('scroll',schedule);window.removeEventListener('resize',schedule)}},[isStatic]);
 const backToRoom=()=>window.scrollTo({top:0,behavior:'auto'});
 return <main ref={root} id="stella-story" className={`book-story ${isStatic?'book-static':''}`}>
  <div ref={frame} className="book-stage" style={{'--progress':0}}>
   <img className="book-room" src={art+'room.png'} alt="" fetchPriority="high"/>
   <div className="book-portrait-plane" aria-hidden="true"><img className="book-portrait" src={art+'portrait.png'} alt="" fetchPriority="high"/></div>
   <section id="stella-welcome" className="book-welcome" aria-label="Welcome to Stella" inert={!isStatic&&chapter===1?true:undefined} data-enter>
    <p className="book-greeting">Come in{name?`, ${name}`:''}. Stay a little.</p>
    <h1>What would you like<br/>to explore today?</h1>
    <div className="book-flourish" aria-hidden="true">⌁</div>
    <button className="paper-question" onClick={onChat}><span aria-hidden="true">✧</span><span>Ask Stella anything…</span><ArrowUpRight/></button>
    <div className="book-topic-row">{readings.map((item,i)=><button className="book-topic" key={item.name} onClick={()=>onSend(item.prompt)}><span className={`book-illustration symbol-${i}`} aria-hidden="true"/><span>{item.name}</span></button>)}</div>
    <p className="book-small-note">Astrology & conversation, with Stella.</p>
   </section>
   <img className="book-foreground" src={art+'foreground.png'} alt="" aria-hidden="true"/>
   <section className="book-reading-table" id="reading-table" aria-label="Choose a reading" inert={!isStatic&&chapter===0?true:undefined}>
    <div className="reading-sheet">
     <div className="reading-sheet-heading"><span className="book-chapter-label">II · At the reading table</span><h2>One question at a time.</h2><p>Pick the thread you’d like to follow. We’ll start there.</p></div>
     <div className="reading-cards">{readings.map((item,i)=><button className="reading-paper-card" key={item.name} onClick={()=>onSend(item.prompt)}><span className="reading-number">0{i+1}</span><span className={`book-illustration symbol-${i}`} aria-hidden="true"/><h3>{item.name}</h3><p>{item.line}</p><span className="reading-open">Start a conversation <ArrowUpRight size={16}/></span></button>)}</div>
     <div className="reading-sheet-foot"><button onClick={onProfiles}>Your birth profiles <ArrowUpRight size={16}/></button><span>For reflection. Your future remains yours.</span><button onClick={onAbout}>Meet Stella <ArrowUpRight size={16}/></button></div>
    </div>
   </section>
   <div className="book-scroll-note"><button onClick={chapter?backToRoom:goToReadings}>{chapter?'Back to the room':'Scroll to unfold'}<ArrowDown size={15} style={chapter?{rotate:'180deg'}:undefined}/></button><div className="book-chapter-track" aria-hidden="true"><span className={chapter===0?'current':''}/><span className={chapter===1?'current':''}/></div><button onClick={onPause} aria-label={motion?'Pause scene movement':'Enable scene movement'}>{motion?<Pause size={13}/>:<Play size={13}/>}<span>{motion?'Pause motion':'Motion off'}</span></button></div>
  </div>
 </main>
}
