import test from 'node:test';
import assert from 'node:assert/strict';
import {consultationHistory, consultationInput, readConsultation, scopedBranch} from './consultation.js';

test('profile and state require an explicit matching grant',()=>{
 const p={id:'p',name:'Test',date:'2000-01-01',time:'08:00',place:'Dhaka',privateNote:'omit'};
 const branch=[{role:'assistant',scope:'a',consultation:{topic:'dasha'}}];
 assert.deepEqual(consultationInput(p,undefined,branch),{});
 assert.deepEqual(consultationInput(undefined,'p',branch),{});
 const payload=consultationInput(p,'p',branch);
 assert.deepEqual(payload.consultation,{topic:'dasha'});
 assert.equal(payload.profile.privateNote,undefined);
});

test('profile switches, revocation and branch edits isolate context',()=>{
 const turns=[{role:'user'},{scope:'a',role:'assistant',consultation:{time:'06:40'}},{scope:'b',role:'user'}];
 assert.deepEqual(scopedBranch(turns,'a'),[]);
 assert.equal(scopedBranch(turns,'b').length,1);
 assert.deepEqual(scopedBranch(turns.slice(0,1),'a'),[]);
 assert.deepEqual(scopedBranch([...turns,{role:'user',scope:'a'}],'a'),[{role:'user',scope:'a'}]);
});

test('server state round-trips as UTF-8 and invalid shapes fail',()=>{
 const state={name:'কলকাতা'};
 assert.deepEqual(readConsultation(Buffer.from(JSON.stringify(state)).toString('base64url')),state);
 assert.equal(readConsultation(null),undefined);
 assert.throws(()=>readConsultation('bnVsbA'));
});

test('interrupted turns preserve last completed state, topic changes require explicit resumption',()=>{
 const p={id:'p',name:'Fixture'};
 const state={topic:'dasha',birth_time_override:'18:40'};
 const first={role:'assistant',consultation:state};
 const pending={role:'assistant',incomplete:true,consultation:{wrong:true}};
 assert.deepEqual(consultationInput(p,'p',[first,pending]).consultation,state);
 assert.equal(consultationInput(p,'p',[first,{role:'assistant',content:'Hello'}]).consultation,undefined);
 assert.deepEqual(consultationInput(p,'p',[first,{role:'assistant',content:'Hello'},{role:'user',content:'Back to my Dasha'}]).consultation,state);
});

test('explicit recall includes an earlier relevant exchange within the request limits',()=>{
 const older=[{role:'user',content:'I practise tabla.'},{role:'assistant',content:'That sounds interesting.'}];
 const fillers=Array.from({length:10},(_,i)=>({role:i%2?'assistant':'user',content:'Other conversation '+i}));
 const branch=[...older,...fillers,{role:'assistant',content:'x'.repeat(2700)},{role:'assistant',content:'unfinished',incomplete:true},{role:'user',content:'Remember the tabla I mentioned earlier?'}];
 const history=consultationHistory(branch);
 assert.deepEqual(history.slice(0,2),older);
 assert.equal(history.length,8);
 assert.ok(history.every(m=>m.content.length<=2400 && m.content!=='unfinished'));
});
