# Stella AI infrastructure handover

Updated 2026-12-03 (Australia/Sydney). This is an installation audit and baseline, not an intelligence or character implementation.

## Machine and environments

- Windows 10 build 26200, Intel i7-class CPU, 16 GiB detected RAM (the requested 32 GiB was not present in this session), RTX 5060, 8,151 MiB VRAM, driver 616.64.
- Existing app environment: `.venv` Python 3.11.16. It remains unchanged and contains FastAPI/Uvicorn, PySwissEph and the existing engines.
- AI environment: `.ai-venv` Python 3.11.16. CUDA PyTorch `2.11.0+cu128`, CUDA runtime 12.8; `torch.cuda.is_available()` is true.
- Free disk measured: ~343.2 GiB at audit time. Models are outside Git under `models/`.
- FFmpeg 9.1 was installed per-user with WinGet; the current process PATH needs a new shell before `ffmpeg` resolves.

## Installed and tested

| Component | Version/source | State | Notes |
|---|---|---|---|
| PyTorch | 2.11.0+cu128 | operational | CUDA smoke matrix passed on RTX 5060; no driver changes made |
| Transformers stack | transformers 5.25.1, accelerate 1.16.0, safetensors 0.8.0, sentencepiece 0.2.3 | installed | ready for future adapters |
| Qwen3-VL | `Qwen/Qwen3-VL-4B-Instruct-GGUF`, revision `1cd86afb9a95c410a6038ab3b40d8b578c892266` | downloaded, not loaded | Q4_K_M 2,497,281,664 bytes plus Q8 vision projector 453,974,304 bytes; official Qwen GGUF repo; llama.cpp runtime is not available as a Windows wheel, so no generation claim |
| Faster Whisper | faster-whisper 1.2.1, CTranslate2 4.9.1, `small` | operational | CPU INT8; synthetic silence smoke passed in 15.77 s; model cached by HF |
| Silero VAD | silero-vad 6.3 | installed | adapter not yet wired |
| Pipecat | pipecat-ai 1.17.0 | installed | pipeline adapter not yet wired |
| Embeddings/RAG | sentence-transformers 6.3.0, `paraphrase-multilingual-MiniLM-L12-v2`, qdrant-client 1.20.0 | operational | CPU embedding dimension 384; in-memory Qdrant smoke returned one hit |
| Palm vision | `samuelwbarber/palm-line-reader` MIT; ONNX Runtime 1.32.0 | operational | FP16 ONNX model ran CPU smoke with finite `[1,4,512,512]`; browser implementation is in third_party; install `onnxruntime-web` in frontend |
| Geography | timezonefinder 9.0.0, geopy 2.5.0, tzdata 2026.6 | installed | no large global place dataset downloaded |
| Existing astronomy | PySwissEph 2.10.3.2 + `backend/ephe` | operational before this work | existing engine/tests preserved; AGPL/professional licensing review required |

## Staged but not downloaded/operational

- `Qwen/Qwen3-4B`: configured in `ai/configs/models.json`, not downloaded to avoid a redundant multi-file full-precision checkpoint before runtime selection.
- IndicF5 (`ai4bharat/IndicF5`, MIT) and Qwen3-TTS (`Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice`) are configured only. No reference voice was created and no voice identity was assigned to Stella. Windows/runtime compatibility and model licensing should be checked before downloading.
- PaddleOCR/Tesseract, MediaPipe Hand Landmarker and vLLM/Ollama were not installed; no public inference server was opened. llama.cpp remains the preferred next runtime to evaluate for the staged GGUF.

## Existing Stella systems found

The app already has a React/Vite frontend, FastAPI backend, local-token proxy, Swiss Ephemeris daily Panjika engine, natal chart module, Vimshottari Dasha module, ephemeris files and 26 passing backend tests. `docs/panjika-engine.md` records unsupported regional/festival/muhurta areas. These components were not replaced.

## Files and commands

- Configuration: `ai/configs/*.json`, schemas in `ai/schemas/`.
- Setup: `scripts/setup_ai_environment.ps1`; model download: `scripts/download_models.py`.
- Diagnostics: `scripts/verify_cuda.py`, `scripts/verify_models.py`, `scripts/check_system_health.py`, `scripts/benchmark_baseline.py`.
- AI start/stop scripts intentionally do not start an unverified server. Existing app: `npm run dev:all`.
- Run regression: `npm test`, `npm run build`, `.venv/Scripts/python.exe -m pytest backend/tests -q`.

## Measurements and decisions for Astra

- CUDA matrix checksum: 16,777,216; benchmark script measured 10.1 MiB allocated for a small CUDA matmul (not a model load). Do not load Qwen, TTS and Whisper simultaneously on 8 GiB VRAM.
- Current health sample measured ~3.5 GiB available RAM and ~343 GiB free disk; repeat before large downloads.
- Qwen multimodal generation remains unresolved until a compatible Windows llama.cpp build or a verified Transformers quantization path is selected.
- Swiss Ephemeris is already used by the app; preserve methodology and licensing boundaries. Do not fabricate Bengali calendar, ritual, palmistry or tarot rules.
- Large model files, datasets, credentials and reference recordings are ignored/not committed.
