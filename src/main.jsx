import React,{useState,useEffect,useRef} from 'react';
import {createRoot} from 'react-dom/client';
import {Home,MessageCircle,Orbit,BookOpen,Settings,Plus,ArrowUp,ArrowLeft,Sun,Moon,Heart,Sparkles,Compass,Paperclip,Mic,Square,Copy,RefreshCw,Pencil,Share2,X,Check,Trash2,Menu,Leaf} from 'lucide-react';
import Markdown from 'react-markdown';
import {initialSettings,readStorage,editConversation,makeReply} from './domain';
import './style.css';
import CollageHome,{BookNavigation,goToReadings} from './CollageHome';
import Panjika from './Panjika';
import ChatWorkspace from './ChatWorkspace';
import {useChatAudio} from './useChatAudio';
import {preparePhoto} from './photo';
import {consultationHistory, consultationInput, readConsultation, scopedBranch} from './consultation';
const art='/art/';
const uid=()=>crypto.randomUUID();
function App(){
 const [settings,setSettings]=useState(()=>readStorage('stella-settings',initialSettings));
 const [profiles,setProfiles]=useState(()=>readStorage('stella-profiles',[]));
 const [activeProfile,setActiveProfile]=useState(()=>readStorage('stella-active-profile',''));
 const [threads,setThreads]=useState(()=>readStorage('stella-threads',[]));
 const [threadId,setThreadId]=useState(null),[view,setView]=useState('home'),[panel,setPanel]=useState(null),[input,setInput]=useState(''),[status,setStatus]=useState('idle'),[toast,setToast]=useState(''),[files,setFiles]=useState([]),[navOpen,setNavOpen]=useState(false),[editing,setEditing]=useState(null);
 const [period,setPeriod]=useState('auto');
 const [activity,setActivity]=useState(''),[failed,setFailed]=useState(false),[uploadProgress,setUploadProgress]=useState(null);
 const imageReader=useRef(null);
 const {voice,readAloud,stopAudio}=useChatAudio({settings,setStatus,setInput,setToast});
 const abort=useRef(false),generation=useRef(0),follow=useRef(true),timer=useRef(),end=useRef(),upload=useRef(),composer=useRef(),recognition=useRef();
 const profile=profiles.find(p=>p.id===activeProfile)||profiles[0];
 const thread=threads.find(t=>t.id===threadId),messages=thread?.messages||[];
 const [pendingGrant,setPendingGrant]=useState(null);
 const grant=threadId?thread?.grant:pendingGrant;
 const sharedProfile=profiles.find(p=>p.id===grant?.profileId);
 const comparisonProfile=sharedProfile && profiles.find(p=>p.id===grant?.comparisonId && p.id!==sharedProfile.id);
 const revoked=grant?.profileId && !sharedProfile || grant?.comparisonId && !comparisonProfile;
 const scope=(grant?.scope||'')+(revoked?':revoked':'');
 function authorizeProfile(profileId,comparisonId=''){
  const next={profileId,comparisonId,scope:uid()};
  if(threadId)setThreads(ts=>ts.map(t=>t.id===threadId?{...t,grant:next}:t));
  else setPendingGrant(next);
 }
 const hour=new Date().getHours(),time=period==='auto'?(hour<6||hour>=20?'night':hour<12?'morning':hour<17?'afternoon':'evening'):period;
 useEffect(()=>{localStorage.setItem('stella-settings',JSON.stringify(settings));document.documentElement.lang=settings.language==='en'?'en':'bn'},[settings]);
 useEffect(()=>{localStorage.setItem('stella-profiles',JSON.stringify(profiles));localStorage.setItem('stella-active-profile',JSON.stringify(activeProfile))},[profiles,activeProfile]);
 useEffect(()=>{try{if(settings.memory)localStorage.setItem('stella-threads',JSON.stringify(threads));else localStorage.removeItem('stella-threads')}catch{setToast('Device storage is full. Recent messages are available in this session.')}},[threads,settings.memory]);
 useEffect(()=>{if(follow.current)end.current?.scrollIntoView({behavior:'auto',block:'end'})},[messages.length,messages.at(-1)?.content,status]);
 useEffect(()=>{if(toast){const t=setTimeout(()=>setToast(''),3500);return()=>clearTimeout(t)}},[toast]);
 useEffect(()=>()=>{clearInterval(timer.current);recognition.current?.stop()},[]);
 useEffect(()=>{if(!panel)return;const previous=document.activeElement;const trap=e=>{if(e.key!=='Tab')return;const items=[...document.querySelectorAll('.modal button:not(:disabled),.modal input,.modal select')].filter(el=>el.offsetParent!==null);const first=items[0],last=items.at(-1);if(e.shiftKey&&document.activeElement===first){e.preventDefault();last?.focus()}else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first?.focus()}};document.addEventListener('keydown',trap);return()=>{document.removeEventListener('keydown',trap);previous?.focus()}},[panel]);
 const requestController=useRef(null);
 function stop(){requestController.current?.abort();stopAudio();setActivity('');setFailed(false);abort.current=true;generation.current++;clearInterval(timer.current);setStatus('idle')}
 function enter(){window.scrollTo({top:0,behavior:'auto'});setView('chat');setNavOpen(false)}
 async function prepareImage(file,palm=false){
  if(!file)return;
  const choice={};imageReader.current=choice;const run=generation.current;const current=()=>imageReader.current===choice&&run===generation.current;
  setUploadProgress(0);let image;
  try{image=(await preparePhoto(file)).image}
  catch(error){if(current()){setUploadProgress(null);setToast(error?.reason==='type'?'Choose a JPEG, PNG or WebP image.':error?.reason==='size'?'Choose an image under 20 MB.':'Could not read this image. Please try again.')}return}
  if(!current()){return}
  setFiles([{name:file.name,image}]);setUploadProgress(null);
  if(palm&&!__PALM_READER__)setToast('Palm line reading is not included in this build. The photo is attached without lines.');
  // A constant condition, so a release build drops the palm reader and its model weights entirely.
  if(__PALM_READER__)if(palm){setStatus('processing');setActivity('palm.segmentation.started');try{const {segmentPalm}=await import('./palmOverlay');const overlay=await segmentPalm(image);if(run===generation.current)setFiles([{name:file.name,image,overlay}])}catch{if(run===generation.current)setToast('Palm lines could not be processed. Try a clear, well-lit palm photo.')}finally{if(run===generation.current){setStatus('idle');setActivity('')}}}
 }
 function newChat(){stop();setThreadId(null);setPendingGrant(null);setInput('');setEditing(null);setFiles([]);enter()}
 function updateMessages(id,fn){setThreads(ts=>ts.map(t=>t.id===id?{...t,messages:fn(t.messages)}:t))}
 async function send(text=input,regenerate=false){
  if((!text.trim()&&!files.length)||['thinking','responding','processing','transcribing','listening'].includes(status))return;
  if(!text.trim())text='What can you identify in this image?';
  if((editing||regenerate)&&((editing?messages.find(m=>m.id===editing):messages.findLast(m=>m.role==='user'))?.scope||'')!==scope){
   setToast('That turn used a different profile selection. Send a new message to continue with the current selection.');return
  }
  stop();abort.current=false;const run=generation.current;follow.current=true;enter();setInput('');setStatus('thinking');
  let id=threadId,base=messages;
  if(editing){base=editConversation(base,editing);setEditing(null)}
  if(regenerate){base=base.slice(0,base.at(-1)?.role==='assistant'?-1:base.length)}
  const original=editing?messages.find(m=>m.id===editing):null;
  const question={id:uid(),role:'user',content:text,files:files.length?files.map(f=>f.name):original?.files,image:files[0]?.image||original?.image,overlay:files[0]?.overlay||original?.overlay};
  const next=regenerate?base:[...base,{...question,scope}];setFiles([]);
  if(!id){id=uid();setThreadId(id);setPendingGrant(null);setThreads(ts=>[{id,title:text.slice(0,42),messages:next,date:Date.now(),grant},...ts])}else updateMessages(id,()=>next);
  const controller=new AbortController(), answerId=uid();
  requestController.current=controller;
  try {
   const branch=scopedBranch(next,scope);
   const history=consultationHistory(branch);
   const image=next.at(-1)?.image;
   const context=consultationInput(sharedProfile,grant?.profileId,branch);
   if(comparisonProfile) context.comparison_profile=consultationInput(comparisonProfile,grant.comparisonId,[]).profile;
   const response=await fetch('/api/characters/stella/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({messages:history,language:settings.language,...context,...(image?{image}:{})}),signal:controller.signal});
   if(!response.ok)throw new Error(response.status===422?'This conversation exceeds the local input limits. Try a shorter message or a new conversation.':'Stella’s local chat service is unavailable. Please retry.');
   if(run!==generation.current)return;
   const event=response.headers.get('X-Stella-Activity')||'';setActivity(event);
   const consultation=sharedProfile?readConsultation(response.headers.get('X-Stella-Consultation')):undefined;
   updateMessages(id,m=>[...m,{id:answerId,role:'assistant',content:'',activity:event,scope,incomplete:true}]);setStatus('responding');
   const reader=response.body.pipeThrough(new TextDecoderStream()).getReader();
   let complete='';while(true){const {done,value}=await reader.read();if(done||run!==generation.current)break;complete+=value;updateMessages(id,m=>m.map(a=>a.id===answerId?{...a,content:a.content+value}:a))}
   if(run===generation.current&&complete)updateMessages(id,ms=>ms.map(m=>m.id===answerId?{...m,incomplete:false,consultation}:m));
   if(run===generation.current && settings.voicePlayback && complete){setActivity('');readAloud(complete);return}
   if(run===generation.current)setStatus('idle');
  }catch(error){if(!controller.signal.aborted){setFailed(true);setToast(error.message);setStatus('error')}}
  finally{if(run===generation.current&&controller.signal.aborted)setActivity('')}
 }
 async function copy(text){try{await navigator.clipboard.writeText(text);setToast('Copied to clipboard')}catch{setToast('Clipboard is unavailable in this browser')}}
 async function share(){const text=messages.map(m=>`${m.role==='user'?'You':'Stella'}: ${m.content}`).join('\n\n');if(!text)return;try{if(navigator.share)await navigator.share({title:thread.title,text});else await copy(text)}catch(e){if(e.name!=='AbortError')setToast('Could not share this conversation')}}
 const topics=[{icon:Heart,label:'Love & relationships',short:'A little clarity of the heart',prompt:'How can I find more clarity in my relationships?'},{icon:BookOpen,label:'Career & purpose',short:'Find your next chapter',prompt:'I’m thinking about my next career move.'},{icon:Orbit,label:'Your birth chart',short:'Get to know your cosmic self',prompt:'Help me understand my birth chart.'},{icon:Compass,label:'Life & its timing',short:'Make space for what’s next',prompt:'I feel unsure about what comes next in life.'}];
 return <div className={`app stella-book ${view} ${time} ${!settings.motion||settings.lowPower?'still':''}`}>
  <BookNavigation home={view==='home'} onHome={()=>{stop();setView('home');window.scrollTo({top:0,behavior:'auto'})}} onReadings={()=>{if(view!=='home'){stop();setView('home');setTimeout(goToReadings,100)}else goToReadings()}} onJournal={()=>setPanel('history')} onExplore={()=>{stop();setView('panjika');window.scrollTo({top:0,behavior:'auto'})}} onSettings={()=>setPanel('settings')}/>
  {view==='home'?<CollageHome motion={settings.motion&&!settings.lowPower} name={profile?.name} onSend={send} onChat={enter} onProfiles={()=>setPanel('profiles')} onAbout={()=>setPanel('about')} onPause={()=>setSettings(s=>({...s,motion:!s.motion,lowPower:false}))}/>:view==='panjika'?<Panjika/>:<ChatWorkspace {...{threads,setThreads,threadId,setThreadId,messages,settings,setSettings,status,activity,input,setInput,editing,setEditing,send,stop,enter,newChat,composer,follow,end,setPanel,profile,profiles,sharedProfile,comparisonProfile,authorizeProfile,files,setFiles,setToast,copy,share,updateMessages,voice,readAloud,failed,uploadProgress,prepareImage}} onHome={()=>{stop();setView('home')}} onPanjika={()=>{stop();setView('panjika')}}/>}
  {panel&&<div className="modal-backdrop" onClick={e=>{if(e.target===e.currentTarget)setPanel(null)}} onKeyDown={e=>{if(e.key==='Escape')setPanel(null)}}><section className="modal" role="dialog" aria-modal="true" aria-labelledby="panel-title"><button autoFocus className="close icon-button" onClick={()=>setPanel(null)} aria-label="Close dialog"><X/></button><span className="modal-star">✦</span><h2 id="panel-title">{({history:'Our conversations',profiles:'Your birth profiles',settings:'Make this space yours',about:'A familiar presence'})[panel]}</h2>
  {panel==='history'&&<><p>{settings.memory?'Conversations are saved on this device.':'Memory is off. Conversations last for this session.'}</p><button className="primary" onClick={()=>{setPanel(null);newChat()}}><Plus size={18}/> Start a conversation</button><div className="history-list">{threads.length?threads.map(t=><div key={t.id}><button onClick={()=>{stop();setThreadId(t.id);setPanel(null);setEditing(null);setInput('');enter()}}><MessageCircle size={18}/><span>{t.title}<small>{new Date(t.date).toLocaleDateString()} · {t.messages.length} messages</small></span></button><button aria-label={'Delete '+t.title} onClick={()=>{if(t.id===threadId){stop();setThreadId(null)}setThreads(ts=>ts.filter(a=>a.id!==t.id))}}><Trash2 size={16}/></button></div>):<p className="empty-note">Your conversations will find a home here.</p>}</div></>}
  {panel==='profiles'&&<><p>A personal reading begins with your story. Profiles are stored in this browser. Select one in the chat composer to share its birth details with Stella’s local service for that conversation.</p>{profiles.map(p=><div className="profile-row" key={p.id}><button onClick={()=>setActiveProfile(p.id)}><span className="avatar">{p.name[0]}</span><span>{p.name}<small>{p.place} · {p.date}</small></span>{profile?.id===p.id&&<Check size={17}/>}</button><button className="icon-button" aria-label={'Delete profile '+p.name} onClick={()=>setProfiles(ps=>ps.filter(a=>a.id!==p.id))}><Trash2 size={16}/></button></div>)}<form className="profile-form" onSubmit={e=>{e.preventDefault();const data=Object.fromEntries(new FormData(e.currentTarget));const p={...data,id:uid()};setProfiles(ps=>[...ps,p]);setActiveProfile(p.id);e.currentTarget.reset();setToast('Birth profile saved on this device')}}><label>Name<input name="name" required maxLength="60" placeholder="What should Stella call you?"/></label><div className="form-grid"><label>Birth date<input type="date" name="date" required max={new Date().toISOString().slice(0,10)}/></label></div><BirthProfileFields/><label className="consent"><input type="checkbox" required/> I agree to save these birth details on this device.</label><button className="primary">Save birth profile</button></form></>}
  {panel==='settings'&&<><p>A few small choices to make Stella feel more like home.</p><label className="setting">Conversation language<select value={settings.language} onChange={e=>setSettings(s=>({...s,language:e.target.value}))}><option value="en">English</option><option value="bn-IN">বাংলা · Kolkata</option><option value="bn-BD">বাংলা · Bangladesh</option></select></label>{[['memory','Remember conversations','Save chat history in this browser. Off by default.'],['motion','Living environment','Gentle environmental and character movement.'],['lowPower','Low-power mode','Pause movement to reduce device workload.']].map(([key,title,description])=><label className="toggle-row" key={key}><span>{title}<small>{description}</small></span><input type="checkbox" checked={settings[key]} onChange={e=>setSettings(s=>({...s,[key]:e.target.checked}))}/></label>)}<p className="privacy-note">This prototype stores saved data locally, without encryption. Turning memory off removes saved chat history; the current session stays visible.</p><button className="danger" onClick={()=>{stop();setThreads([]);setProfiles([]);setActiveProfile('');setThreadId(null);setInput('');setFiles([]);setSettings(initialSettings);setToast('Profiles and conversations deleted')}}><Trash2 size={16}/> Delete all my local data</button></>}
  {panel==='about'&&<><p>Stella is a thoughtful companion inspired by Bengali storytelling and the traditions of Vedic astrology.</p><p>She believes a good conversation can make room for a new perspective — without fear, pressure, or promises about your future.</p><div className="about-note"><strong>An interactive first chapter</strong><p>This working prototype includes original generated art, independent scene layers, chat interactions, and local birth profiles. Chat runs locally with Qwen and can consult the chart and daily Panjika engines.</p></div><button className="primary" onClick={()=>{setPanel(null);enter()}}>Say hello to Stella</button></>}
  </section></div>}{toast&&<div className="toast" role="status"><Check size={16}/>{toast}</div>}
 </div>
}
createRoot(document.getElementById('root')).render(<App/>);
import BirthProfileFields from './BirthProfileFields';
