import {useEffect,useRef} from 'react';
export function useChatAudio({settings,setStatus,setInput,setToast}){
 const rec=useRef(),seq=useRef(0),request=useRef();
 function stopAudio(){seq.current++;request.current?.abort();if(rec.current?.state==='recording')rec.current.stop();window.speechSynthesis?.cancel()}
 useEffect(()=>()=>stopAudio(),[]);
 async function voice(){
  if(rec.current?.state==='recording'){rec.current.stop();return}
  stopAudio();const run=seq.current;let stream;
  try{stream=await navigator.mediaDevices.getUserMedia({audio:true});if(run!==seq.current){stream.getTracks().forEach(t=>t.stop());return}
   const r=new MediaRecorder(stream);rec.current=r;const chunks=[];r.ondataavailable=e=>chunks.push(e.data);
   const deadline=setTimeout(()=>{if(r.state==='recording')r.stop()},60000);
   r.onstop=async()=>{clearTimeout(deadline);stream.getTracks().forEach(t=>t.stop());if(run!==seq.current)return;setStatus('transcribing');
    try{request.current=new AbortController();const res=await fetch('/api/characters/stella/transcribe',{method:'POST',body:new Blob(chunks,{type:r.mimeType}),signal:request.current.signal});if(!res.ok)throw Error();const {text}=await res.json();if(run===seq.current){if(text)setInput(s=>(s+' '+text).trim());else setToast('No speech detected. Try again.')}}catch{if(run===seq.current)setToast('Local transcription unavailable.')}finally{if(run===seq.current)setStatus('idle')}
   };r.start();setStatus('listening')
  }catch(error){stream?.getTracks().forEach(t=>t.stop());setToast(({NotAllowedError:'Microphone access was denied. Allow microphone access for this site in your browser, then try again.',NotFoundError:'No microphone was found. Connect one and try again.',NotReadableError:'The microphone could not be opened. Check your selected input device.'})[error.name]||'This browser could not start recording. Open Stella in Chrome or Edge and allow microphone access.');setStatus('idle')}
 }
 function readAloud(text){stopAudio();const run=seq.current;const synth=window.speechSynthesis;const v=synth?.getVoices().find(v=>v.localService&&v.lang.startsWith(settings.language.slice(0,2)));if(!v){setToast('No local voice installed for this language.');setStatus('idle');return}const u=new SpeechSynthesisUtterance(text);u.voice=v;u.onstart=()=>{if(run===seq.current)setStatus('speaking')};u.onend=u.onerror=()=>{if(run===seq.current)setStatus('idle')};synth.speak(u)}
 return {voice,stopAudio,readAloud};
}
