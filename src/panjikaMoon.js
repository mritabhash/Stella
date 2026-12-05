// The Panjika page shows the Moon's rise and set by two conventions, each labelled. The backend returns
// both: `events` uses the standard convention, `panjika_moon` the one Drik Panchang uses
// (docs/development/verification/MOON_RISE_SET_VALIDATION.md).
export const STANDARD_NOTE = 'Standard moonrise and moonset: the upper edge of the Moon on the horizon, with atmospheric refraction, on this civil date. The US Naval Observatory uses this convention.';
export const DRIK_NOTE = 'Panjika moonrise and moonset: the centre of the Moon on the horizon, without refraction, in the Panjika day from this sunrise to the next. Drik Panchang uses this convention. The two can differ by several minutes.';

// `time(value, withDate)` formats an instant in the place's time zone. A Panjika-day event after midnight
// falls on the next civil date, so its date is shown.
export function drikMoonLine(data, time) {
 const moon = data.panjika_moon;
 if (!moon) return 'Panjika convention (Drik): no sunrise at this place on this date, so there is no Panjika day.';
 const show = value => value ? time(value, value.slice(0, 10) !== data.date) : 'none in this Panjika day';
 return `Panjika convention (Drik): moonrise ${show(moon.moonrise)} · moonset ${show(moon.moonset)}`;
}
