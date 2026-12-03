import {spawn} from 'node:child_process';
import {existsSync} from 'node:fs';
const python=process.platform==='win32'?'.venv/Scripts/python.exe':'.venv/bin/python';
if(!existsSync(python)){console.error('Set up .venv first; see docs/panjika-engine.md.');process.exit(1)}
const children=[];let stopping=false;
function stop(code=0){if(stopping)return;stopping=true;for(const child of children)child.kill();process.exitCode=code}
function start(command,args){const child=spawn(command,args,{stdio:'inherit'});children.push(child);child.on('error',error=>{console.error(error.message);stop(1)});child.on('exit',code=>{if(!stopping)stop(code??1)});return child}
process.on('SIGINT',()=>stop());process.on('SIGTERM',()=>stop());
start(python,['-m','uvicorn','backend.app:app','--host','127.0.0.1','--port','8001']);
start(process.execPath,['node_modules/vite/bin/vite.js','--host','127.0.0.1','--strictPort']);
