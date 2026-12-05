"""Measure how many model tokens a picture takes, as the chat service prepares it.

Starts the model on loopback, sends drawn pictures of several shapes with a short question, and
compares the model's own prompt-token count with the same question alone. Reserve the GPU first:

    python scripts/agents/coordinate.py gpu TASK --agent NAME --note "Picture tokens" -- ^
        .venv/Scripts/python.exe scripts/measure_image_tokens.py --server PATH/llama-server.exe --output FILE
"""
import argparse
import base64
import io
import json
import subprocess
import sys
import time
from pathlib import Path

import httpx
from PIL import Image, ImageDraw, ImageOps

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.app import TOKEN, TOKEN_PATH  # noqa: E402

MODEL = ROOT / "models/qwen3-vl-4b-instruct-gguf"
URL = "http://127.0.0.1:8099"
# Sizes as a phone or camera sends them, before the service shrinks them to fit 1024 x 1024.
SIZES = [(4032, 3024), (3024, 4032), (4000, 4000), (1920, 1080), (1080, 1920), (3000, 800), (800, 3000),
         (1024, 1024), (640, 480), (300, 300), (64, 64)]


def drawn(width, height):
    picture = Image.new("RGB", (width, height), (150, 200, 240))
    draw = ImageDraw.Draw(picture)
    for n in range(12):
        draw.ellipse((n * width // 12, n * height // 12, (n + 2) * width // 12, (n + 2) * height // 12),
                     fill=(20 * n, 200 - 10 * n, 90))
    return picture


def prepared(picture):
    """The same steps as the chat endpoint: fit within 1024 x 1024, then JPEG at quality 85."""
    picture.thumbnail((1024, 1024))
    buffer = io.BytesIO()
    ImageOps.exif_transpose(picture).convert("RGB").save(buffer, format="JPEG", quality=85)
    return picture.size, "data:image/jpeg;base64," + base64.b64encode(buffer.getvalue()).decode()


def prompt_tokens(client, image=None):
    content = "Describe it." if image is None else [
        {"type": "text", "text": "Describe it."}, {"type": "image_url", "image_url": {"url": image}}]
    response = client.post("/v1/chat/completions", json={
        "messages": [{"role": "user", "content": content}], "max_tokens": 1, "temperature": 0})
    response.raise_for_status()
    return response.json()["usage"]["prompt_tokens"]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--server", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    options = parser.parse_args()
    model = subprocess.Popen(
        [options.server, "-m", MODEL / "Qwen3VL-4B-Instruct-Q4_K_M.gguf", "--mmproj", MODEL / "mmproj-Qwen3VL-4B-Instruct-Q8_0.gguf",
         "--host", "127.0.0.1", "--port", "8099", "-c", "8192", "-np", "2", "--api-key-file", TOKEN_PATH,
         "--no-webui", "--log-disable"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        client = httpx.Client(base_url=URL, timeout=120, trust_env=False, headers={"Authorization": "Bearer " + TOKEN})
        deadline = time.monotonic() + 180
        while True:
            try:
                if client.get("/health").status_code == 200:
                    break
            except httpx.HTTPError:
                pass
            if time.monotonic() > deadline or model.poll() is not None:
                sys.exit("The model did not start.")
            time.sleep(.5)
        alone = prompt_tokens(client)
        rows = []
        for width, height in SIZES:
            size, image = prepared(drawn(width, height))
            rows.append(dict(sent=[width, height], model_saw=list(size), tokens=prompt_tokens(client, image) - alone))
            print(json.dumps(rows[-1]), flush=True)
        options.output.write_text(json.dumps(dict(question_alone=alone, pictures=rows), indent=1) + "\n", encoding="utf-8")
    finally:
        model.terminate()
        model.wait(20)


if __name__ == "__main__":
    main()
