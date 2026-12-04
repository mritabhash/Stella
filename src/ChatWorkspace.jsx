import React,{useEffect,useState,useRef} from 'react';
import ChatReading from './ChatReading';
import {Menu,Plus,Send,Square,Mic,Paperclip,BookOpen,Bookmark,Settings,Search,ChevronDown,ArrowDown,House,Volume2,Copy,Pencil,RotateCw,ThumbsUp,ThumbsDown} from 'lucide-react';
import MiniatureCharacter from './MiniatureCharacter';
import './chat-workspace.css';

export default function ChatWorkspace(p){
 const [open,setOpen]=useState(()=>innerWidth>720),[search,setSearch]=useState(''),[section,setSection]=useState('Chats'),[jump,setJump]=useState(false),[preview,setPreview]=useState('');
 const picker=useRef(),isPalm=useRef(false);
 const busy=['responding','thinking','processing','transcribing','listening','speaking'].includes(p.status);
 const pref=(key,value)=>p.setSettings(s=>({...s,[key]:value}));
 const select=t=>{p.stop();p.setThreadId(t.id);p.setEditing(null);p.setFiles([]);p.setInput(t.draft||'');if(innerWidth<721)setOpen(false)};
 const draft=value=>{p.setInput(value);if(p.threadId)p.setThreads(ts=>ts.map(t=>t.id===p.threadId?{...t,draft:value}:t))};
 const submit=()=>{if(!busy){draft('');p.send(p.input)}};
 const mark=(id,key,value)=>p.updateMessages(p.threadId,ms=>ms.map(m=>m.id===id?{...m,[key]:value}:m));
 const attach=palm=>{isPalm.current=palm;picker.current.click()};
 useEffect(()=>{const el=p.composer.current;if(el){el.style.height='auto';el.style.height=Math.min(el.scrollHeight,140)+'px'}},[p.input]);
 const icon=(label,Icon,fn,extra={})=><button type="button" title={label} aria-label={label} onClick={fn} {...extra}><Icon size={17}/></button>;
 const filtered=p.threads.filter(t=>(section==='Archive'?t.archived:!t.archived)&&(section!=='Saved readings'||t.messages.some(m=>m.saved))&&t.title.toLowerCase().includes(search.toLowerCase()));
 const list=filtered.map((t,i)=><React.Fragment key={t.id}>{(!i||new Date(t.date).toDateString()!==new Date(filtered[i-1].date).toDateString())&&<small>{new Date(t.date).toLocaleDateString(undefined,{month:'long',day:'numeric'})}</small>}<div className="folio-entry"><button onClick={()=>select(t)}>{t.title}</button><details><summary aria-label="Conversation actions">···</summary><div>{['Rename',t.archived?'Restore':'Archive','Delete'].map(action=><button key={action} onClick={()=>{if(action==='Delete'){if(!confirm('Delete this conversation?'))return;if(t.id===p.threadId)p.newChat();p.setThreads(ts=>ts.filter(x=>x.id!==t.id));return}const title=action==='Rename'?prompt('Conversation title',t.title)?.trim():t.title;if(title)p.setThreads(ts=>ts.map(x=>x.id===t.id?{...x,title,archived:action==='Rename'?x.archived:!x.archived}:x))}}>{action}</button>)}</div></details></div></React.Fragment>);
 return <div className={'folio-chat '+(open?'with-sidebar ':'')+(p.messages.length?'active':'welcome')}>
 {open&&<aside className="folio-sidebar"><header>✧ Stella {icon('Collapse sidebar',Menu,()=>setOpen(false))}</header><button onClick={p.newChat}><Plus/>New chat</button><label><Search size={16}/><input aria-label="Search conversations" placeholder="Search conversations" value={search} onChange={e=>setSearch(e.target.value)}/></label><button onClick={p.onPanjika}><BookOpen/>Panjika library</button><button onClick={()=>setSection('Saved readings')}><Bookmark/>Saved readings</button><div className="folio-history"><select aria-label="Conversation collection" value={section} onChange={e=>setSection(e.target.value)}>{['Chats','Archive','Saved readings'].map(s=><option key={s}>{s}</option>)}</select>{list}{!list.length&&<p>No conversations here yet.</p>}</div><footer><button onClick={()=>p.setPanel('profiles')}>{p.profile?.name||'Birth profiles'}</button><button onClick={()=>p.setPanel('settings')}><Settings/>Settings</button><button onClick={()=>p.setPanel('about')}>About Stella</button></footer></aside>}
 <main className="folio-main"><header>{!open&&icon('Open sidebar',Menu,()=>setOpen(true))}<span>Stella <i>/</i> Conversation</span>{icon('Return home',House,p.onHome)}</header>
 {p.messages.length>0&&<div className="folio-thread" onScroll={e=>{const el=e.currentTarget;p.follow.current=el.scrollHeight-el.scrollTop-el.clientHeight<90;setJump(!p.follow.current)}}><div>{p.messages.map(m=><article key={m.id} className={'folio-msg '+m.role}>{m.image&&<img src={m.overlay||m.image} alt={m.overlay?'Detected palm line overlay':'Attached image'}/>}<ChatReading message={m}/><div className="folio-actions">{icon('Copy',Copy,()=>p.copy(m.content))}{m.role==='user'?icon('Edit message',Pencil,()=>{p.setEditing(m.id);p.setInput(m.content);p.composer.current.focus()},{disabled:busy}):<>{icon('Save reading',Bookmark,()=>mark(m.id,'saved',!m.saved),{'aria-pressed':!!m.saved})}{icon('Helpful',ThumbsUp,()=>mark(m.id,'rating',1),{'aria-pressed':m.rating===1})}{icon('Unhelpful',ThumbsDown,()=>mark(m.id,'rating',-1),{'aria-pressed':m.rating===-1})}{icon('Read aloud',Volume2,()=>p.readAloud(m.content),{disabled:busy})}{m===p.messages.at(-1)&&icon('Regenerate',RotateCw,()=>p.send(p.messages.filter(x=>x.role==='user').at(-1).content,true),{disabled:busy})}</>}</div></article>)}<div ref={p.end}/></div></div>}
 <div className="folio-compose">{!p.messages.length&&<div className="folio-welcome"><span>✧</span><h1>What’s on your mind?</h1><p>I’m Stella. Pull up a chair.</p></div>}
 {jump&&icon('Jump to latest',ArrowDown,()=>p.end.current?.scrollIntoView())}
 <MiniatureCharacter status={p.status} settings={p.settings} event={p.activity} previewState={preview}/>
 <div className="folio-paper">{p.editing&&<button onClick={()=>{p.setEditing(null);draft('')}}>Cancel edit ×</button>}
 {p.profiles.length>0&&<label className="consultation-profile">Share birth profile with this chat
  <select aria-label="Share birth profile with this chat" disabled={busy||!!p.editing} value={p.sharedProfile?.id||''}
   onChange={e=>p.authorizeProfile(e.target.value)}>
   <option value="">None</option>
   {p.profiles.map(profile=><option key={profile.id} value={profile.id}>{profile.name} · {profile.place}</option>)}
  </select>
 </label>}
 {p.sharedProfile && p.profiles.length>1 && <label className="consultation-profile">Comparison profile
  <select aria-label="Share a second profile for comparison" disabled={busy||!!p.editing} value={p.comparisonProfile?.id||''}
   onChange={e=>p.authorizeProfile(p.sharedProfile.id,e.target.value)}>
   <option value="">None</option>
   {p.profiles.filter(profile=>profile.id!==p.sharedProfile.id).map(profile=><option key={profile.id} value={profile.id}>{profile.name} · {profile.place}</option>)}
  </select>
 </label>}
 {p.files.map(f=><div className="folio-file" key={f.name}><img src={f.overlay||f.image} alt="Attachment preview"/>{f.name}<button onClick={()=>p.setFiles([])}>Remove</button></div>)}
 <textarea ref={p.composer} aria-label="Message Stella" rows="1" placeholder="Ask Stella anything…" value={p.input} onChange={e=>draft(e.target.value)} onKeyDown={e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.nativeEvent.isComposing&&matchMedia('(pointer:fine)').matches){e.preventDefault();submit()}}}/>
 <div className="folio-controls">{icon('Attach image',Paperclip,()=>attach(false),{disabled:busy})}<input hidden type="file" ref={picker} accept="image/jpeg,image/png,image/webp" onChange={e=>{p.prepareImage(e.target.files[0],isPalm.current);e.target.value=''}}/><details><summary>Tools <ChevronDown size={13}/></summary><div><button onClick={p.onPanjika}>Panjika library</button><button onClick={()=>attach(true)}>Trace palm lines</button><label><input type="checkbox" checked={!!p.settings.voicePlayback} onChange={e=>pref('voicePlayback',e.target.checked)}/>Read replies aloud</label>{[['characterVisible','Show miniature'],['idleAnimations','Idle movement'],['characterInteractions','Tap to greet']].map(([key,label])=><label key={key}><input type="checkbox" checked={p.settings[key]!==false} onChange={e=>pref(key,e.target.checked)}/>{label}</label>)}{import.meta.env.DEV&&location.search.includes('character-preview')&&<select aria-label="Development pose preview" value={preview} onChange={e=>setPreview(e.target.value)}><option value="">Live</option>{Object.keys(import.meta.glob('/public/art/chibi/*.webp')).map(k=>k.split('/').pop().split('.')[0]).map(s=><option key={s}>{s}</option>)}</select>}</div></details><span/>{p.status==='listening'?<><small role="status">Recording…</small><button type="button" onClick={p.stop}>Cancel</button><button type="button" onClick={p.voice}>Finish recording</button></>:p.status==='transcribing'?<small role="status">Transcribing…</small>:icon('Voice input',Mic,p.voice,{disabled:busy})}{p.status==='listening'?null:busy?icon('Stop',Square,p.stop):icon('Send message',Send,submit,{disabled:!p.input.trim()&&!p.files.length})}</div></div>
 {p.uploadProgress!==null&&<progress value={p.uploadProgress} max="100"/>}{p.failed&&<button onClick={()=>p.send(p.messages.filter(x=>x.role==='user').at(-1)?.content,true)}>Retry response</button>}
 {!p.messages.length&&<div className="folio-starters"><button onClick={()=>p.send('Help me understand my birth chart.')}>My birth chart</button><button onClick={()=>p.send('Today’s Panjika in Kolkata')}>Kolkata’s Panjika today</button><button onClick={()=>attach(true)}>Palm reading</button></div>}</div></main></div>
}
