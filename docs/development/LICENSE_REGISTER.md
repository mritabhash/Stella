# LICENSE REGISTER

Checked 2026-12-05 by Claude (task R01-LIC-001) on branch `claude/licences`. This register records the licence each component declares and where that was read. It is not legal advice. Items marked **decision** need the developer, and possibly a lawyer, before a public beta or any distribution.

How it was gathered: installed package metadata in `.venv` and `.ai-venv` (`importlib.metadata`, the `License-Expression` field or licence classifiers), `package-lock.json` licence fields, the GitHub licence API for upstream repositories, the Hugging Face model API (`cardData.license`) for model weights, and the licence and README files kept beside the data in this repository.

## Decisions needed before a public beta

| # | Item | What the sources say | What is needed |
|---|---|---|---|
| D1 | **Swiss Ephemeris and pyswisseph** | `backend/ephe/LICENSE` (aloistr/swisseph at commit 2358368) offers two licences: the GNU AGPL or the paid Swiss Ephemeris Professional Licence. The developer must choose one before distributing software. Under the AGPL, the whole project must be under the AGPL or a compatible licence. pyswisseph 2.10.3.2 declares AGPL-3.0 (package metadata and the astrorigin/pyswisseph GitHub licence). | **Decision:** choose either (a) the AGPL for Stella's backend, which means offering the corresponding source to the service's network users, or (b) buying the Professional Licence (an expense). The GitHub repository mritabhash/Stella is public but currently declares **no licence**, and `package.json` is marked private, so neither choice has been made. |
| D2 | **Palm-line model training data** | The code and weights are MIT (samuelwbarber/palm-line-reader, GitHub licence API and README). The README says the training labels were made from a few thousand palm photos scraped from r/PalmReading. The MIT licence covers the author's work. It says nothing about the rights to those photos or the people in them. | **Decision:** whether to ship this model in a public beta given its training-data provenance. The code and weights are untracked in `ai/third_party` and are not in the GitHub repository. |
| D3 | **Fonts from Google's servers** | `src/style.css`, `src/collage.css` and `src/rhea/style.css` load six families from `fonts.googleapis.com`. All six are under the SIL Open Font License 1.1, and none reserves its name (see Fonts below). The licence allows use, self-hosting and redistribution, including with software, provided the fonts are not sold on their own. | **Decision:** whether to keep the remote fonts. Every visitor's browser contacts Google, which may need a privacy-notice line. Self-hosting is permitted by the licence. Changing the stylesheet is an interface change outside this task. |
| D4 | **Artwork** | `public/` is untracked. `public/art-catalog.html` says the environment art was made with the built-in image generation tool. `docs/ai/CHARACTER_ASSET_MANIFEST.json` records the chibi sheet as a "User-supplied approved chibi expression sheet". No licence or terms of use is recorded for either. | **Decision:** record the terms that apply to the generated images and confirm the rights to the supplied character sheet. |
| D5 | **GeoNames attribution** | `backend/geodata/README.md`: GeoNames cities500 data, packaged by geonamescache 3.0.2 (MIT code), under CC BY 4.0. The birth-place field shows "GeoNames" (`src/BirthProfileFields.jsx:40`). | **Check:** CC BY 4.0 asks for attribution with a licence reference. A credits or about page that names GeoNames and links CC BY 4.0 would cover this. Adding one is an interface change for the design owner. |

## Shipped with or used by the running services

### Calculation and data

| Component | Version / revision | Licence | Source checked |
|---|---|---|---|
| pyswisseph | 2.10.3.2 | AGPL-3.0 | package metadata; GitHub astrorigin/pyswisseph |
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
| Inter | Rasmus Andersson | OFL 1.1 | none | github.com/googlefonts/inter |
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

## What the public repository distributes

The weights, the palm-reader code, artwork, `.runtime` data and private profiles are kept out of Git (AGENTS.md). The public GitHub repository therefore distributes Stella's own source and the GeoNames admin1 file. It also distributes the two Swiss Ephemeris files, `backend/ephe/*.se1`, which are tracked and fall under D1.

## To repeat this check

```
.venv/Scripts/python.exe -c "import importlib.metadata as m; [print(d.metadata['Name'], d.version, d.metadata.get('License-Expression') or [c for c in d.metadata.get_all('Classifier') or [] if c.startswith('License')]) for d in m.distributions()]"
node -e "const l=require('./package-lock.json');const c={};for(const[p,v]of Object.entries(l.packages))if(p)c[(v.dev?'dev ':'')+v.license]=(c[(v.dev?'dev ':'')+v.license]||0)+1;console.log(c)"
```

Run the same Python line with `.ai-venv/Scripts/python.exe` for the AI environment. Recheck this register whenever a dependency, model or dataset is added or upgraded.
