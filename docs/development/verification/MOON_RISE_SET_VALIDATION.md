# Moonrise and moonset validation (P1-ASTRO-001)

Prepared by Claude on 2026-12-05 for Astra's PANCHANG_COMPARISON finding: Stella's moon times differed from Drik Panchang by about 4 to 8 minutes, and Tokyo had no moonrise on 2 December. Branch `claude/p1-astronomy-accuracy`.

## Finding

Stella's times are correct under the standard astronomical convention. Drik Panchang publishes under a different, consistent convention. There is no implementation defect.

| Convention | Definition | Used by |
|---|---|---|
| Standard | Upper limb of the Moon on the horizon, standard refraction, seen from the place (topocentric), within the civil day | Stella's `events`; the US Naval Observatory |
| Drik | Centre of the Moon on the true horizon, no refraction, seen from the place, within the Panjika day (sunrise to the next sunrise) | Drik Panchang's published times; now also Stella's `panjika_moon` |

## Evidence

1. **Reproduced.** London 2026-11-12: Stella 10:59:09 and 17:41:19, as Astra reported.
2. **Altitude check.** At Drik's 11:07 and 17:33 the Moon's topocentric true altitude is -0.037° and +0.012°, that is, its centre is on the geometric horizon. At Stella's times the centre is 0.80° below it: 0.25° semidiameter plus about 0.57° refraction, as the standard definition requires.
3. **Convention sweep** (Swiss Ephemeris `rise_trans`, London):

   | Flags | Rise | Set |
   |---|---|---|
   | Upper limb, refraction (Stella) | 10:59:10 | 17:41:20 |
   | Disc centre | 11:01:39 | 17:38:52 |
   | No refraction | 11:04:51 | 17:35:39 |
   | **Disc centre, no refraction** | **11:07:23** | **17:33:07** |
   | `BIT_HINDU_RISING` | 10:24:00 | 18:16:07 |

4. **Drik, three places** (`moon_rise_set_drik.json`): disc centre without refraction gives London 11:07:22 and 17:33:06 (published 11:07, 17:33), Kolkata 03:35:13 on 6 December and 13:59:58 (published 03:35 Dec 06, 14:00), and Tokyo 00:52:00 on 3 December and 12:19:49 (published 00:52 Dec 03, 12:20). All six are within 23 seconds.
5. **Tokyo.** There is no moonrise between midnight and midnight on 2 December; the Naval Observatory agrees. Drik's 00:52 on 3 December falls inside the Panjika day that began at sunrise on 2 December.
6. **Independent standard reference** (`moon_rise_set_usno.json`): 120 cases from the US Naval Observatory API: Kolkata, Siliguri, Dhaka, Chattogram, Singapore, Tokyo, Sydney, London, New York and Tromsø; dates from 1905 to 2100 across seasons and phases. Every event that exists in one exists in the other, including 26 days without a moonrise or moonset. Largest differences: 34 s outside the Arctic (the reference is rounded to the minute, which alone accounts for up to 30 s), 63 s at Tromsø.

## Causes checked

| Candidate | Result |
|---|---|
| Observer coordinates, time zone | Same preset coordinates; Stella's sunrise and sunset match Drik's to the minute, so neither is the cause |
| Parallax (topocentric or geocentric) | Both conventions are topocentric; the geocentric Hindu rising is 35 minutes off |
| Refraction | Accounts for about half the difference |
| Upper limb or centre | Accounts for the rest |
| Solver precision, ephemeris | Within 34 s of an independent ephemeris |
| Elevation | Both use sea level; not tested further |
| Day window | Explains Tokyo, and Kolkata's moonrise on the next date |

## Tolerances

- Standard times against the Naval Observatory: 45 s below 60° latitude, 90 s above. Tested in `backend/tests/test_moon_rise_set.py`.
- Drik convention against Drik's published minutes: 45 s.

## Not yet established

- Which convention printed Bengali Panjikas (Bisuddha Siddhanta, Gupta Press) use for moonrise; they follow Surya Siddhanta methods and were not available to check.
- Elevation and real weather are not modelled.
- Six Drik cases are a small sample; add more before claiming general agreement.

## Decision for the developer and Astra

The developer chose to show both, labelled. The moon cells are marked "standard"; a line below them gives the Drik moonrise and moonset, with the date when the event falls after midnight. The method notes describe both conventions. Times are shown to the minute as the browser formats them (truncated, not rounded), so Kolkata's 2026-12-05 Drik moonset shows as 13:59 where Drik Panchang prints 14:00. The seconds agree within the tested 45 seconds.
