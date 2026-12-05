# LICENSE REGISTER

Checked 2026-12-05 by Claude (task R01-LIC-001) on branch `claude/licences`, and corrected the same day for Astra's AR-009 and AR-014 findings (task R01-LIC-003, branch `claude/p0-licence-corrections`). This register records the licence each component declares and where that was read. It is not legal advice. Items marked **decision** need the developer, and possibly a lawyer, before a public beta or any distribution.

How it was gathered: installed package metadata in `.venv` and `.ai-venv` (`importlib.metadata`, the `License-Expression` field or licence classifiers), `package-lock.json` licence fields, the GitHub licence API for upstream repositories, the Hugging Face model API (`cardData.license`) for model weights, and the licence and README files kept beside the data in this repository.

## Decisions needed before a public beta

| # | Item | What the sources say | What is needed |
|---|---|---|---|
| D1a | **Swiss Ephemeris (the C library and the `.se1` files)** | `backend/ephe/LICENSE` (aloistr/swisseph at commit 2358368) offers two licences: the GNU AGPL or the paid Swiss Ephemeris Professional Licence. The developer must choose one before distributing software. | **Decision:** the AGPL, or the Professional Licence (an expense). |
| D1b | **pyswisseph, the Python wrapper** | A separate work with its own licence. pyswisseph 2.10.3.2 declares only AGPL-3.0: the classifier in its installed metadata, `pyswisseph-2.10.3.2.dist-info/LICENSE.txt`, and the "Licensing" section of the astrorigin/pyswisseph README, which says the package "adopts" AGPL-3.0 and that only the bundled swisseph library is dual-licensed. No commercial alternative for the wrapper is offered in those sources. | **Decision, linked to D1a:** buying the Professional Licence for the library would not by itself relicense the wrapper. Keeping pyswisseph means meeting the AGPL for it; otherwise ask its author for other terms or replace it with a binding under compatible terms. Ask a lawyer before relying on this reading. Under the AGPL, users who interact with the service over a network must be offered its corresponding source. The GitHub repository mritabhash/Stella is public but declares **no licence**, and `package.json` is marked private, so no choice has been made. Putting the calculations behind an API does not, by itself, remove these obligations. |
| D2 | **Palm-line model training data** | The code and weights are MIT (samuelwbarber/palm-line-reader, GitHub licence API and README). The README says the training labels were made from a few thousand palm photos scraped from r/PalmReading. The MIT licence covers the author's work. It says nothing about the rights to those photos or the people in them. | **Decision:** whether to ship this model in a public beta given its training-data provenance. The code and weights are untracked in `ai/third_party` and are not in the GitHub repository. |
| D3 | **Fonts from Google's servers** | `src/style.css`, `src/collage.css` and `src/rhea/style.css` load six families from `fonts.googleapis.com`. All six are under the SIL Open Font License 1.1, and none reserves its name (see Fonts below). The licence allows use, self-hosting and redistribution, including with software, provided the fonts are not sold on their own. | **Decision:** whether to keep the remote fonts. Every visitor's browser contacts Google, which may need a privacy-notice line. Self-hosting is permitted by the licence. Changing the stylesheet is an interface change outside this task. |
| D4 | **Artwork** | `public/` is untracked. `public/art-catalog.html` says the environment art was made with the built-in image generation tool. `docs/ai/CHARACTER_ASSET_MANIFEST.json` records the chibi sheet as a "User-supplied approved chibi expression sheet". No licence or terms of use is recorded for either. Now recorded in `ARTWORK_REGISTER.md`: the 29 PNGs carry C2PA content credentials naming ChatGPT gpt-image and OpenAI's media service (read, not cryptographically verified); the 32 chibi sprites carry none, and their source sheet is not in the repository. | **Decisions D4a to D4d** in `ARTWORK_REGISTER.md`: the account and terms for the generated images, the chibi sheet's origin, whether the site keeps the art library and unused images, and whether to say the art is AI-generated. |
| D5 | **GeoNames attribution** | `backend/geodata/README.md`: GeoNames cities500 data, packaged by geonamescache 3.0.2 (MIT code), under CC BY 4.0. The birth-place field shows "GeoNames" (`src/BirthProfileFields.jsx:40`). | **Check:** CC BY 4.0 asks for attribution with a licence reference. The credit now has one source, `backend/geodata/attribution.json`. Place search returns it as `attribution`, and every build writes it into `THIRD_PARTY_NOTICES.txt`. What the screens must show is in INTERFACE_CONTRACTS.md, "Credits for GeoNames data". Showing it is an interface change for the design owner, and chat answers do not yet carry it. |

## Shipped with or used by the running services

### Calculation and data

| Component | Version / revision | Licence | Source checked |
|---|---|---|---|
| pyswisseph (wrapper code) | 2.10.3.2 | AGPL-3.0 only (D1b) | installed `LICENSE.txt` and classifier; astrorigin/pyswisseph README "Licensing" |
| Swiss Ephemeris C library, compiled into pyswisseph | as bundled in pyswisseph 2.10.3.2 | AGPL or Swiss Ephemeris Professional (D1a) | astrorigin/pyswisseph README, which refers to `libswe/LICENSE` |
| Swiss Ephemeris files `sepl_18.se1`, `semo_18.se1` | aloistr/swisseph 2358368, SHA-256 in `backend/ephe/manifest.json` | AGPL or Swiss Ephemeris Professional (D1) | `backend/ephe/LICENSE` |
| GeoNames cities500 via geonamescache | 3.0.2 | data CC BY 4.0 (D5); package MIT | `backend/geodata/README.md`; GitHub yaph/geonamescache |
| GeoNames `admin1CodesASCII.txt` | SHA-256 in `backend/geodata/README.md` | CC BY 4.0 | same |
| tzdata | 2026.6 | Apache-2.0 | package metadata |

### Model weights and runtimes

| Component | Revision | Licence | Source checked |
|---|---|---|---|
| Qwen3-VL-4B-Instruct (GGUF Q4_K_M and mmproj Q8_0) | Qwen/Qwen3-VL-4B-Instruct-GGUF 1cd86af | Apache-2.0 | Hugging Face API for the GGUF repository and its base model; local `models/qwen3-vl-4b-instruct-gguf/README.md` front matter. No `LICENSE` file is in the local model folder, although `scripts/download_models.py` asks for one. Apache-2.0 asks redistributors to include the licence text. We do not redistribute the weights. |
| llama.cpp | b12939 (Windows Vulkan build) | MIT | GitHub ggml-org/llama.cpp. The local build folder holds only `LICENSE-LLVM-OpenMP`. |
| faster-whisper-small weights | Systran/faster-whisper-small | MIT | Hugging Face API. The original openai/whisper-small is Apache-2.0 on Hugging Face. |
| faster-whisper | 1.2.1 | MIT | package metadata; GitHub SYSTRAN/faster-whisper |
| paraphrase-multilingual-MiniLM-L12-v2 | e8f8c21 | Apache-2.0 | local model card; Hugging Face API. Used only for the retrieval evaluation, not shipped. |
| palm-line-reader code and ONNX weights | untracked copy in `ai/third_party` | MIT (D2) | GitHub licence API; README |
| onnxruntime / onnxruntime-web | 1.32.0 / ^1.31.1 | MIT | package metadata; `package-lock.json` |
| IndicF5, Qwen3-TTS, Qwen3-4B | configured, not downloaded | not checked | Check when they are downloaded. The voice-performance rights for any cloned or custom voice also need recording. |

### Fonts

Read on 2026-12-05 from each family's `METADATA.pb` and `OFL.txt` in the google/fonts repository at commit 4662aa00aa3c. The fonts are loaded from Google at run time, not kept in this repository.

| Family | Designer | Licence | Reserved font name | Upstream |
|---|---|---|---|---|
| Cormorant Garamond | Christian Thalmann | OFL 1.1 | none | github.com/googlefonts/Cormorant |
| Inter | Rasmus Andersson | OFL 1.1 | none | github.com/rsms/inter, the project named in the copyright line of Google's `OFL.txt` ("The Inter Project Authors (https://github.com/rsms/inter)"). Google's `METADATA.pb` points to its own copy, github.com/googlefonts/inter. |
| Noto Sans Bengali | Google | OFL 1.1 | none | github.com/notofonts/bengali |
| Caveat | Impallari Type | OFL 1.1 | none | github.com/googlefonts/caveat |
| DM Sans | Colophon Foundry | OFL 1.1 | none | github.com/googlefonts/dm-fonts |
| Space Grotesk | Florian Karsten | OFL 1.1 | none | github.com/floriankarsten/space-grotesk |

If the fonts are hosted here, each family's `OFL.txt` with its copyright line must go with the font files.

### Python, app environment (`.venv`, 28 packages)

All permissive except one:

- **AGPL-3.0:** pyswisseph (D1).
- **MPL-2.0:** certifi. File-level copyleft, which applies only if certifi's own files are modified.
- **MIT, MIT-CMU, BSD, Apache-2.0, ISC, PSF-2.0:** all the rest. That includes fastapi, starlette, uvicorn, pydantic, httpx, pillow (MIT-CMU), pytest, geonamescache and tzdata.

### Python, AI environment (`.ai-venv`, 131 packages)

Most are permissive. These have conditions to note:

| Package | Licence | Used by the services? |
|---|---|---|
| timezonefinder-data 3.2026.3.post1 | ODbL-1.0 | No. Nothing in `backend` or `scripts` imports timezonefinder. |
| num2words 0.5.14 | LGPL | Not imported directly. It is a dependency of the voice stack. |
| soxr 1.2.0 | LGPL-2.1-or-later | Not imported directly. It is an audio dependency. |
| tqdm | MPL-2.0 AND MIT | Tooling only |
| llvmlite 0.50.0 | metadata says UNKNOWN; GitHub numba/llvmlite declares BSD-2-Clause | Not imported directly. It is a numba dependency. |
| regex | Apache-2.0 AND CNRI-Python | Permissive |

The backend imports only `faster_whisper` from this environment. The rest serve local experiments and the voice prototype.

### JavaScript (`package-lock.json`)

- **Production packages, 124:** MIT 109, BSD-3-Clause 10, ISC 3, Apache-2.0 2.
- **Development packages, 63:** MIT 61, ISC 1, BSD-3-Clause 1.
- No package without a licence and no copyleft licence was found.

### Knowledge sources and historical texts

Source terms for the panjika glossary are in `SOURCE_REGISTER.md`. The library refuses to serve a quotation unless its source permits reproduction (`backend/knowledge`, tested in `test_a_quotation_needs_permission_to_reproduce_it`). Every shipped passage is an application-authored summary, not a quotation.

## What is distributed, and by which route

### The public GitHub repository (source)

Weights, the palm-reader code, artwork, `.runtime` data and private profiles are kept out of Git (AGENTS.md). The repository distributes Stella's own source, the GeoNames admin1 file (CC BY 4.0, D5) and the two Swiss Ephemeris files `backend/ephe/*.se1` (D1a).

### The public GitHub Pages site

https://mritabhash.github.io/Stella/ is served from the `gh-pages` branch (Pages API: legacy build from `gh-pages` at `/`). Its only commit, d48ee80 at 2026-12-05 11:55 +11:00, says it was built from `main` at 4b41def. Claude did not publish it. Inspected read-only on 2026-12-05:

| What | Files | Size | Licence position |
|---|---|---|---|
| Palm-reader model `assets/student_fp16-DNvIvwto.onnx` | 1 | 11.3 MB, SHA-256 e2c9f826676b3aaf0a715f3087fcd4fc0b4dccd8c53de05fd26696a8399f8dd6, identical to `ai/third_party/palm-line-reader/models/student_fp16.onnx` | MIT weights, training-data provenance unresolved (**D2**) |
| ONNX Runtime Web: `assets/ort-wasm-simd-threaded-qh98TCA_.wasm` (SHA-256 4b884c20…001d) and `assets/ort.wasm.bundle.min-DLiJXddA.js` (4ccd7d81…e3d7) | 2 | 14.9 MB | MIT (onnxruntime-web 1.31.1). No licence text is shipped with it |
| Chibi expression sheet `art/chibi/*.webp` | 32 | 0.2 MB | Cut from a user-supplied sheet of unrecorded origin (**D4b**) |
| Other artwork: `art/*.png`, `art/rhea`, `art/rig`, `art/stella-collage` | 29 | 63.9 MB | Generated with ChatGPT gpt-image, per embedded content credentials (**D4a**) |
| App code and styles: `index.html`, `rhea.html`, `assets/*.js`, `assets/*.css` | 8 | 0.7 MB | Stella's own code (no licence declared) and the MIT and ISC packages in the bundle. No notices file is shipped |

The scan found no source maps, no tokens or keys, no personal records and no loopback addresses in the published files. The app's own API paths (`/api/characters/stella/...`) are present, as in any build; they reach nothing on GitHub Pages, and the page says so in its banner. Nothing was changed on the site.

### By component class

| Class | Delivered to | Items | Licence position |
|---|---|---|---|
| Backend Python packages | Server only | `.venv`, see below | All permissive except pyswisseph (D1b) |
| Ephemeris data | Server; also in the public repository | `backend/ephe/*.se1` | D1a |
| GeoNames data | Server; also in the public repository | cities500 via geonamescache, admin1 file | CC BY 4.0, attribution needed (D5) |
| Browser JavaScript | Every visitor | 75 packages and the vendored palm-reader code in the default build, 74 packages in the release build, counted from the bundle | MIT (73) and ISC (2); texts now shipped in `THIRD_PARTY_NOTICES.txt` |
| Browser model weights and runtime | Every visitor, in the default build only | palm-reader ONNX model, ONNX Runtime Web | D2; onnxruntime-web's licence text still to be added |
| Browser fonts | Loaded from Google by every visitor | six families | OFL 1.1 (D3); not in the build |
| Browser artwork | Every visitor, from `public/` | 61 images | D4 |
| Server model weights | Server only, never distributed | Qwen3-VL-4B, faster-whisper-small | Apache-2.0 and MIT; not redistributed |
| Training datasets | Not distributed | palm-reader labels (upstream), none of Stella's own yet | D2 |
| Knowledge sources | Server; application-authored summaries | `SOURCE_REGISTER.md` | Quotations refused without permission |

## Notices and the release build

- Every build now writes `THIRD_PARTY_NOTICES.txt` beside `index.html` (`scripts/third-party-notices.mjs`). It lists each package and vendored folder that the bundle actually contains, with version, declared licence and full licence text. Packages whose npm folder lacks a licence file take it from `licenses/NAME/`, copied from upstream with the commit recorded in `licenses/README.md`. A package with no licence text found is named in a WARNING at the top of the file and in the build log.
- `npm run build:release` builds without the palm reader: no ONNX model, no ONNX Runtime, and the palm option attaches the photo without lines and says the feature is not in this build. It needs nothing outside the repository, so it also works from a clean checkout. CI runs it and fails if the palm reader or a missing notice appears.
- Still open: onnxruntime-web's npm package has no licence file, and github.com/microsoft/onnxruntime answered 404 on 2026-12-05, so its MIT text is not yet kept. The default build therefore warns. The release build does not contain it.
- Artwork is still copied from `public/` into both builds. Leaving it out would change how the app looks, so it waits for D4. Before a release, `scripts/artwork_register.py --check` confirms that every image in `public/` is in `ARTWORK_REGISTER.json` unchanged.

## To repeat this check

```
.venv/Scripts/python.exe -c "import importlib.metadata as m; [print(d.metadata['Name'], d.version, d.metadata.get('License-Expression') or [c for c in d.metadata.get_all('Classifier') or [] if c.startswith('License')]) for d in m.distributions()]"
node -e "const l=require('./package-lock.json');const c={};for(const[p,v]of Object.entries(l.packages))if(p)c[(v.dev?'dev ':'')+v.license]=(c[(v.dev?'dev ':'')+v.license]||0)+1;console.log(c)"
```

Run the same Python line with `.ai-venv/Scripts/python.exe` for the AI environment. Recheck this register whenever a dependency, model or dataset is added or upgraded.
