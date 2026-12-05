import test from 'node:test';
import assert from 'node:assert/strict';
import {preparePhoto, fittedSize, PhotoError, SENT_LIMIT, CHOSEN_LIMIT} from './photo.js';

// Stand-ins for the browser: a "file" names its pixel size, and encoding records what was asked for.
function tools({width, height, sizes = {}, unreadable = false, writes = ['image/png', 'image/jpeg']}) {
 const calls = {encode: [], closed: 0};
 return {calls, tools: {
  decode: async () => { if (unreadable) throw new Error('bad'); return {width, height, close: () => calls.closed++}; },
  encode: async (bitmap, size, type, quality) => {
   calls.encode.push({size, type, quality});
   const written = writes.includes(type) ? type : 'image/png';
   return {type: written, size: sizes[`${written}:${quality ?? ''}`] ?? 500_000, written};
  },
  read: async blob => blob.original ? `original:${blob.name}` : `encoded:${blob.written}`,
 }};
}
const file = (size, type = 'image/jpeg') => ({type, size, name: 'photo', original: true});

test('a photo that already fits is sent unchanged, byte for byte', async () => {
 const {calls, tools: t} = tools({width: 1024, height: 768});
 const result = await preparePhoto(file(SENT_LIMIT), t);
 assert.deepEqual(result, {image: 'original:photo', width: 1024, height: 768, changed: false});
 assert.equal(calls.encode.length, 0);
 assert.equal(calls.closed, 1);
});

test('a large phone photo is shrunk to the size the model sees, losslessly', async () => {
 const {calls, tools: t} = tools({width: 4032, height: 3024});
 const result = await preparePhoto(file(4_800_000), t);
 assert.deepEqual(result, {image: 'encoded:image/png', width: 1024, height: 768, changed: true});
 assert.deepEqual(calls.encode.map(c => c.type), ['image/png']);
});

test('portrait and panorama photos keep their shape', () => {
 assert.deepEqual(fittedSize(3024, 4032), {width: 768, height: 1024});
 assert.deepEqual(fittedSize(3000, 800), {width: 1024, height: 273});
 assert.deepEqual(fittedSize(800, 3000), {width: 273, height: 1024});
 assert.deepEqual(fittedSize(640, 480), {width: 640, height: 480});
 assert.deepEqual(fittedSize(20000, 10), {width: 1024, height: 1});
});

test('a small picture in a large file is written again at the same size', async () => {
 const {calls, tools: t} = tools({width: 1000, height: 1000});
 await preparePhoto(file(SENT_LIMIT + 1, 'image/png'), t);
 assert.deepEqual(calls.encode[0].size, {width: 1000, height: 1000});
});

test('JPEG at high quality is used only when the lossless picture would be too large', async () => {
 const {calls, tools: t} = tools({width: 4000, height: 4000, sizes: {'image/png:': SENT_LIMIT + 1}});
 const result = await preparePhoto(file(9_000_000), t);
 assert.equal(result.image, 'encoded:image/jpeg');
 assert.deepEqual(calls.encode.map(c => [c.type, c.quality]), [['image/png', undefined], ['image/jpeg', 0.95]]);
});

test('a browser that cannot write JPEG is not mistaken for one that did', async () => {
 const {tools: t} = tools({width: 4000, height: 4000, writes: ['image/png'], sizes: {'image/png:': SENT_LIMIT + 1, 'image/png:0.95': 1000, 'image/png:0.9': 1000}});
 await assert.rejects(preparePhoto(file(9_000_000), t), e => e instanceof PhotoError && e.reason === 'size');
});

test('a photo that cannot be brought under the limit is refused', async () => {
 const sizes = {'image/png:': SENT_LIMIT + 1, 'image/jpeg:0.95': SENT_LIMIT + 1, 'image/jpeg:0.9': SENT_LIMIT + 1};
 const {calls, tools: t} = tools({width: 4000, height: 4000, sizes});
 await assert.rejects(preparePhoto(file(9_000_000), t), e => e.reason === 'size');
 assert.equal(calls.closed, 1);
});

test('unsupported, oversized and unreadable files are refused with a reason', async () => {
 const {tools: t} = tools({width: 10, height: 10});
 await assert.rejects(preparePhoto(file(1000, 'image/heic'), t), e => e.reason === 'type');
 await assert.rejects(preparePhoto(file(CHOSEN_LIMIT + 1), t), e => e.reason === 'size');
 await assert.rejects(preparePhoto(file(1000), tools({width: 1, height: 1, unreadable: true}).tools), e => e.reason === 'unreadable');
});
