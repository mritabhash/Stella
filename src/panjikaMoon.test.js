import test from 'node:test';
import assert from 'node:assert/strict';
import {drikMoonLine} from './panjikaMoon.js';

const time = (value, withDate) => value.slice(11, 16) + (withDate ? ` (${value.slice(0, 10)})` : '');

test('the Drik moon times are labelled with their convention', () => {
 const data = {date: '2026-12-05', panjika_moon: {moonrise: '2026-12-05T11:07:12+00:00', moonset: '2026-12-05T17:33:40+00:00'}};
 assert.equal(drikMoonLine(data, time), 'Panjika convention (Drik): moonrise 11:07 · moonset 17:33');
});

test('a Drik moonrise after midnight shows its date', () => {
 const data = {date: '2026-12-02', panjika_moon: {moonrise: '2026-12-03T00:52:10+09:00', moonset: '2026-12-02T12:20:00+09:00'}};
 assert.equal(drikMoonLine(data, time), 'Panjika convention (Drik): moonrise 00:52 (2026-12-03) · moonset 12:20');
});

test('a missing event and a day without sunrise are said, not left blank', () => {
 assert.match(drikMoonLine({date: '2026-12-05', panjika_moon: {moonrise: null, moonset: '2026-12-05T17:33:40+00:00'}}, time), /moonrise none in this Panjika day/);
 assert.match(drikMoonLine({date: '2026-12-21', panjika_moon: null}, time), /no sunrise at this place/);
});
