import test from 'node:test';
import assert from 'node:assert/strict';
import {editConversation,makeReply} from './domain.js';
test('editing removes the old turn and every dependent answer',()=>{const m=[{id:'a'},{id:'b'},{id:'c'}];assert.deepEqual(editConversation(m,'b'),[{id:'a'}]);assert.deepEqual(editConversation(m,'missing'),m)});
test('chart requests disclose missing calculations',()=>{assert.match(makeReply('Read my birth chart','en',{}),/not connected/)});
test('regional language routes produce distinct Bengali samples',()=>{const a=makeReply('hello','bn-IN'),b=makeReply('hello','bn-BD');assert.notEqual(a,b);assert.match(a,/নমুনা/);assert.match(b,/নমুনা/)});
