# SOURCE REGISTER

Swiss Ephemeris files and their recorded digests are under backend/ephe. The Panjika glossary is described below. Vimshottari computation conventions are recorded in backend/dasha.py. Historical almanac publications and ritual rules require provenance and usage review before ingestion.

## Panjika glossary passages

backend/knowledge/panjika-glossary.json holds 20 passages in English and Bengali, permitted for Stella only. backend/knowledge/sources.json holds their source. Passage ids are permanent. Do not change or reuse them.

All 20 cite the explanation page of the India Meteorological Department's Rashtriya Panchang, https://packolkata.imd.gov.in/panchang/en/explanation. They are application-authored summaries, not quotations. Claude fetched the page on December 5, 2026 and compared the summaries with it. No subject expert or native Bengali speaker has reviewed them, so `expert_review` and `bengali_review` are null in every record.

The page footer reads “© Government of India | All Rights Reserved” and shows no reuse licence. Linking to it does not establish a right to redistribute its text, so do not copy its wording into the collection.

## Changing the library

- Correct a passage: edit its text, raise its `revision` and the collection `version`, and update `checked`. Clear any review date that no longer applies.
- Withdraw a passage: set its `enabled` to false. To withdraw a source and everything that cites it, set `enabled` to false on the source.
- Add a source: record its licence and `use`. Keep `status` as `candidate` until someone has read it; candidates are never served. Quotations load only from `public-domain` or `licensed` sources.
- Add a collection: create another JSON file in backend/knowledge. A character must be listed by both the collection and the source.

Run the tests and restart the chat service afterwards. An invalid collection is logged and left out whole. An invalid sources.json stops the service from starting.
