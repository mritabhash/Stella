import test from 'node:test';import assert from 'node:assert/strict';import{drawCards,cards,reply}from './domain.js';
test('a spread contains three unique cards without mutating the deck',()=>{const original=cards.map(c=>c.id);for(let n=0;n<30;n++){const s=drawCards();assert.equal(s.length,3);assert.equal(new Set(s.map(c=>c.id)).size,3)}assert.deepEqual(cards.map(c=>c.id),original)});
test('tarot response references the actual draw',()=>{const spread=drawCards(()=>0.5);const r=reply('Read my cards',spread);for(const c of spread)assert.ok(r.includes(c.name))});
test('astrology does not fabricate a chart',()=>{assert.match(reply('Tell me my birth chart'),/not connected/)});
