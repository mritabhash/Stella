# SOURCE REGISTER

Swiss Ephemeris files and their recorded digests are under backend/ephe. The Panjika glossary is described below. Vimshottari computation conventions are recorded in backend/dasha.py. Historical almanac publications and ritual rules require provenance and usage review before ingestion.

## Panjika glossary passages

backend/panjika_glossary.py holds four records, each with English and Bengali text and permitted for Stella only: panjika-glossary:tithi, panjika-glossary:nakshatra, panjika-glossary:karana and panjika-glossary:yoga. The ids are permanent. Do not change or reuse them when wording, aliases or sources change.

All four cite the explanation page of the India Meteorological Department's Rashtriya Panchang, https://packolkata.imd.gov.in/panchang/en/explanation. The explanations are application-authored summaries, not quotations. On December 5, 2026 the page was fetched and an automated reading found support for all four definitions: 12° per tithi, 27 nirayana divisions per nakshatra cycle, 6° per karana, and the Sun and Moon longitude sum in 27 parts for yoga. No subject expert or native Bengali speaker has reviewed the records.

The page footer reads “© Government of India | All Rights Reserved” and shows no reuse licence. Linking to it does not establish a right to redistribute its text, so do not copy its wording into the collection.
