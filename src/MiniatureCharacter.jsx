import React, {useEffect, useRef, useState} from 'react';
import {choosePose, isImmediate} from './characterController';
import './miniature-character.css';

const sprite = state => '/art/chibi/' + state + '.webp';
const backup = '/art/rig/miniature.png';
const statuses = {thinking:'Preparing a response',responding:'Writing a response',listening:'Listening',speaking:'Speaking'};

export default function MiniatureCharacter({status='idle',settings={},event='',expression,previewState,previewSpeed=1}) {
  const [reduced,setReduced] = useState(()=>window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  const [hidden,setHidden] = useState(document.hidden);
  const [idle,setIdle] = useState(null);
  const [reaction,setReaction] = useState(null);
  const [front,setFront] = useState('idle');
  const [back,setBack] = useState(null);
  const [liveEvent,setLiveEvent] = useState('');
  const entered = useRef(0), cooldown = useRef(0);
  const visible = settings.characterVisible !== false;
  const still = reduced || hidden || settings.motion === false || settings.lowPower || settings.characterIntensity === 'off';

  useEffect(()=>{
    const media=window.matchMedia('(prefers-reduced-motion: reduce)');
    const change=()=>setReduced(media.matches), visibility=()=>setHidden(document.hidden);
    media.addEventListener('change',change);document.addEventListener('visibilitychange',visibility);
    return ()=>{media.removeEventListener('change',change);document.removeEventListener('visibilitychange',visibility)};
  },[]);
  useEffect(()=>{
    if(!visible || hidden)return;
    const preload=setTimeout(()=>{for(const pose of ['idle','greeting','thinking','listening'])new Image().src=sprite(pose)},350);
    return ()=>clearTimeout(preload);
  },[visible,hidden]);
  useEffect(()=>{
    setLiveEvent(event);
    if(!event)return;
    const timeout=setTimeout(()=>setLiveEvent(''),event.endsWith('.ready') || event.startsWith('conversation.') ? 1700 : 10000);
    return ()=>clearTimeout(timeout);
  },[event]);
  useEffect(()=>{
    setIdle(null);
    if(still || !visible || settings.idleAnimations === false || status!=='idle' || previewState)return;
    let timeout;
    function rest(){
      timeout=setTimeout(()=>{
        setIdle(Math.random()<0.5?'reading':'resting');
        timeout=setTimeout(()=>{setIdle(null);rest()},1750);
      },18000+Math.random()*22000);
    }
    rest();return ()=>clearTimeout(timeout);
  },[still,visible,settings.idleAnimations,status,previewState]);
  useEffect(()=>{
    if(!reaction)return;
    const timeout=setTimeout(()=>setReaction(null),1100);
    return ()=>clearTimeout(timeout);
  },[reaction]);
  const desired=choosePose({status,event:liveEvent,staticMode:still,expression,reaction,
    idle:idle==='resting'?null:idle,preview:import.meta.env.DEV?previewState:null});
  useEffect(()=>{
    if(desired===front || !visible)return;
    let cancelled=false;
    const immediate=isImmediate(desired,liveEvent,still) || status==='error' || status==='interrupted' || front==='speaking';
    const wait=immediate ? 0 : Math.max(0,280-(performance.now()-entered.current));
    const timeout=setTimeout(()=>{
      const img=new Image();
      const enter=pose=>{if(!cancelled){setBack(still?null:front);setFront(pose);entered.current=performance.now()}};
      img.onload=()=>enter(desired);img.onerror=()=>enter('idle');img.src=sprite(desired);
    },wait);
    return ()=>{cancelled=true;clearTimeout(timeout)};
  },[desired,front,visible,still,liveEvent,status]);
  useEffect(()=>{
    if(back===null)return;
    const timeout=setTimeout(()=>setBack(null),210);
    return ()=>clearTimeout(timeout);
  },[back,front]);
  function interact(pose){
    if(still || settings.characterInteractions===false || status!=='idle' || Date.now()<cooldown.current)return;
    cooldown.current=Date.now()+2000;setReaction(pose);
  }
  if(!visible)return null;
  const interactive=settings.characterInteractions!==false && !still;
  const Shell=interactive?'button':'span';
  function fallback(e){
    const img=e.currentTarget;
    if(img.getAttribute('src')!==backup)img.src=backup;else img.style.visibility='hidden';
  }
  return <div className="stella-perch" data-state={front} data-motion={still?'off':settings.characterIntensity||'subtle'}
      data-resting={Boolean(idle==='resting' && front==='idle')} style={{'--pose-speed':previewSpeed}}>
    <Shell className="stella-perch-hit" {...(interactive?{type:'button','aria-label':'Wave to Stella',onClick:()=>interact('greeting'),
      onPointerEnter:e=>{if(e.pointerType==='mouse')e.currentTarget.dataset.glance='true'},onPointerLeave:e=>{delete e.currentTarget.dataset.glance}}:{'aria-hidden':true})}>
      <span className="stella-perch-shadow" aria-hidden="true"/>
      <span className="stella-perch-figure">
        {back && !still && <img className="stella-pose-out" src={sprite(back)} alt="" onError={fallback}/>}
        <img key={front} className="stella-pose-in" src={sprite(front)} alt="" decoding="async" onError={fallback}/>
      </span>
    </Shell>
    <span className="stella-status-only" role="status">{statuses[status]||''}</span>
  </div>;
}
