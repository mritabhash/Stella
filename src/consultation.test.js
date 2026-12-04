import test from 'node:test';
import assert from 'node:assert/strict';
import {consultationInput, readConsultation, scopedBranch} from './consultation.js';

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
