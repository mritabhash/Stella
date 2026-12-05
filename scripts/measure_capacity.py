"""Measure how Stella's chat, picture and voice requests behave with several simultaneous users.

Starts its own language model and chat service on loopback with a temporary account database and
synthetic users, then stops them. Pictures are drawn by this script and voice clips are spoken by
the Windows speech synthesiser, so no real person's image or voice is used. Reserve the GPU first:

    python scripts/agents/coordinate.py gpu TASK --agent NAME --note "Capacity" -- ^
        .venv/Scripts/python.exe scripts/measure_capacity.py --server PATH/llama-server.exe --output FILE
"""
import argparse
import base64
import io
import json
import os
import platform
import socket
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "models/qwen3-vl-4b-instruct-gguf"
CHAT = "http://127.0.0.1:8100"
PASSWORD = "synthetic capacity password"
BIRTH = dict(name="Fixture", date="1999-12-02", time="18:15", place="Kolkata")
# Each question is (text, uses the saved birth profile, kind of request).
# Calculations and sourced definitions, which never use the model.
FAST = [("What is today's tithi in Kolkata?", False, "fast"), ("What is a nakshatra?", False, "fast"),
        ("What is my current dasha?", True, "fast"), ("করণ মানে কী?", False, "fast")]
# Ordinary conversation, which always does.
MODEL_CHAT = [("I had a long day at work. Can we talk for a bit?", False, "model"), ("আজ মনটা ভালো নেই। একটু কথা বলবে?", False, "model"),
              ("Suggest three quiet things to do on a rainy evening.", False, "model"),
              ("Ami notun shohore eshechi, bhalo lagche na.", False, "model")]
# A conversation already under way, asking for an answer near the 320-token limit.
LONG_CHAT = [("Write me a detailed story of about 300 words about a lost kite in a monsoon town.", False, "model"),
             ("Describe a whole imaginary Sunday in the hills for me, hour by hour, in about 300 words.", False, "model")]
# A picture sent with a question.
IMAGE = [("What do you see in this picture?", False, "image"), ("এই ছবিতে কী আছে?", False, "image")]
# A recorded clip sent for transcription. The text is what the synthesiser speaks.
SPOKEN = "Stella, what is today's tithi in Kolkata, and when does the moon rise tonight?"
VOICE = [(SPOKEN, False, "voice")]
EARLIER = [dict(role=role, content=f"{n}. {text}") for n, (role, text) in enumerate([
    ("user", "I moved to a small town last month and I am still getting used to how quiet the evenings are. " * 3),
    ("assistant", "Quiet evenings can feel strange at first. A short walk or a little music may help you settle into them. " * 3)] * 3)]
WORKLOADS = {"fast": FAST, "model": MODEL_CHAT, "long": LONG_CHAT, "mixed": [q for pair in zip(FAST, MODEL_CHAT) for q in pair],
             "image": IMAGE, "voice": VOICE, "media": [MODEL_CHAT[0], IMAGE[0], VOICE[0], FAST[0], IMAGE[1], MODEL_CHAT[2]]}
KINDS = ("fast", "model", "image", "voice")


def synthetic_image():
    """A 900 x 600 drawing of a house under a sun, sent as the app sends a photo."""
    from PIL import Image, ImageDraw
    picture = Image.new("RGB", (900, 600), (150, 200, 240))
    draw = ImageDraw.Draw(picture)
    draw.rectangle((0, 420, 900, 600), fill=(90, 160, 80))
    draw.ellipse((680, 60, 800, 180), fill=(250, 210, 60))
    draw.rectangle((250, 260, 520, 460), fill=(200, 90, 70))
    draw.polygon([(230, 260), (385, 140), (540, 260)], fill=(120, 60, 50))
    draw.rectangle((360, 350, 420, 460), fill=(80, 50, 30))
    buffer = io.BytesIO()
    picture.save(buffer, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()


def synthetic_speech(folder):
    """WAV bytes of SPOKEN in the Windows speech synthesiser's default voice."""
    path = Path(folder) / "spoken.wav"
    script = ("Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
              f"$s.SetOutputToWaveFile('{path}'); $s.Speak('{SPOKEN.replace(chr(39), chr(39) * 2)}'); $s.Dispose()")
    subprocess.run(["powershell", "-NoProfile", "-Command", script], check=True, capture_output=True, timeout=60)
    return path.read_bytes()


MEDIA = {}


def port_open(port):
    with socket.socket() as s:
        s.settimeout(1)
        return s.connect_ex(("127.0.0.1", port)) == 0


def wait_for(check, process, seconds=180):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"A service stopped with code {process.returncode}.")
        try:
            if check():
                return
        except httpx.HTTPError:
            pass
        time.sleep(.5)
    raise RuntimeError("A service did not start in time.")


class GpuMemory(threading.Thread):
    """Highest total GPU memory in use, including other programs."""
    def __init__(self):
        super().__init__(daemon=True)
        self.peak, self.done = 0, threading.Event()

    def run(self):
        while not self.done.wait(1):
            out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True)
            self.peak = max(self.peak, int(out.stdout.split()[0]) if out.returncode == 0 and out.stdout.split() else 0)


class User:
    def __init__(self, name, token):
        from backend import accounts
        self.client = httpx.Client(base_url=CHAT, timeout=200, trust_env=False, headers={"x-stella-token": token})
        invite = accounts.issue_code()
        session = self.call("POST", "", "/register", json=dict(invite=invite, username=name, password=PASSWORD))
        self.client.headers["Authorization"] = "Bearer " + session["token"]
        self.call("PATCH", "", json=dict(save_history=True))
        self.profile = self.call("POST", "", "/profiles", json=BIRTH)["id"]
        self.thread = self.call("POST", "/characters/stella/conversations", json=dict(title="Capacity"))["id"]
        self.sent = []

    def call(self, method, *path, **kwargs):
        response = self.client.request(method, "/api/account" + "".join(path), **kwargs)
        response.raise_for_status()
        return response.json()

    def ask(self, question, personal, kind):
        if kind == "voice":
            return self.transcribe()
        earlier = EARLIER if (question, personal, kind) in LONG_CHAT else []
        body = dict(messages=[*earlier, dict(role="user", content=question)], language="en", conversation_id=self.thread)
        if personal:
            body["profile_id"] = self.profile
        if kind == "image":
            body["image"] = MEDIA["image"]
        start, first, text, status = time.perf_counter(), None, "", 0
        try:
            with self.client.stream("POST", "/api/characters/stella/chat", json=body) as response:
                status = response.status_code
                for chunk in response.iter_text():
                    first = first or time.perf_counter() - start
                    text += chunk
        except httpx.HTTPError as error:
            status = type(error).__name__
        if status == 200:
            self.sent.append(question)
        return dict(kind=kind, status=status, first=first, total=time.perf_counter() - start, characters=len(text))

    def transcribe(self):
        """Not saved to history. One clip is transcribed at a time; others are refused with 429."""
        start, text, status = time.perf_counter(), "", 0
        try:
            response = self.client.post("/api/characters/stella/transcribe", content=MEDIA["voice"],
                                        headers={"content-type": "audio/wav"})
            status = response.status_code
            if status == 200:
                text = response.json()["text"]
        except httpx.HTTPError as error:
            status = type(error).__name__
        total = time.perf_counter() - start
        return dict(kind="voice", status=status, first=total if text else None, total=total, characters=len(text),
                    words_heard=words_heard(text))

    def history_is_own(self):
        saved = self.call("GET", f"/characters/stella/conversations/{self.thread}")["messages"]
        return [m["content"] for m in saved if m["role"] == "user"] == self.sent


def words_heard(text):
    """Share of the spoken words found in a transcript, a rough check that transcription worked."""
    import re
    spoken, heard = (set(re.findall(r"[a-z']+", s.lower())) for s in (SPOKEN, text))
    return round(len(spoken & heard) / len(spoken), 2)


def percentile(values, share):
    ordered = sorted(values)
    return round(ordered[max(0, -(-len(ordered) * share // 100) - 1)], 2)


def summarise(rows):
    good = [r for r in rows if r["status"] == 200 and r["characters"]]
    failures = {}
    for r in rows:
        if r not in good:
            failures[str(r["status"])] = failures.get(str(r["status"]), 0) + 1
    result = dict(requests=len(rows), answered=len(good), failures=failures)
    if good:
        result["median_reply_characters"] = statistics.median(r["characters"] for r in good)
    if heard := [r["words_heard"] for r in good if "words_heard" in r]:
        result["lowest_share_of_words_heard"] = min(heard)
    for field, key in (("first", "first_text_s"), ("total", "complete_s")):
        values = [r[field] for r in good]
        if values:
            result[key] = dict(median=round(statistics.median(values), 2), p95=percentile(values, 95), max=round(max(values), 2))
    return result


def stage(workload, count, rounds, token):
    """Every user sends its next question as soon as the previous answer ends, which is harsher than real use."""
    users = [User(f"{workload}-{count}-{i}", token) for i in range(count)]
    questions = WORKLOADS[workload]
    barrier = threading.Barrier(count)

    def run(index):
        barrier.wait()
        rows = []
        for step in range(rounds):
            rows.append(users[index].ask(*questions[(index + step) % len(questions)]))
        return rows
    start = time.perf_counter()
    with ThreadPoolExecutor(count) as pool:
        rows = [row for result in pool.map(run, range(count)) for row in result]
    seconds = time.perf_counter() - start
    time.sleep(.5)  # The last turns are saved just after their replies end.
    result = dict(workload=workload, users=count, seconds=round(seconds, 1), answers_per_minute=round(
        60 * sum(r["status"] == 200 for r in rows) / seconds, 1), histories_correct=all(u.history_is_own() for u in users))
    for kind in KINDS:
        if selected := [r for r in rows if r["kind"] == kind]:
            result[kind] = summarise(selected)
    for user in users:
        user.client.close()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--server", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--slots", type=int, default=1, help="replies the model writes at once; each gets 4096 tokens of context")
    parser.add_argument("--users", type=int, nargs="+", default=[1, 3, 5, 10])
    parser.add_argument("--workloads", nargs="+", choices=WORKLOADS, default=["fast", "model", "long", "mixed"])
    parser.add_argument("--rounds", type=int, default=4)
    options = parser.parse_args()
    if port_open(8099) or port_open(8100):
        sys.exit("Port 8099 or 8100 is in use. Stop the running Stella services first.")
    processes = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        os.environ["STELLA_ACCOUNTS_DB"] = str(Path(folder) / "capacity.sqlite")
        sys.path.insert(0, str(ROOT))
        from backend.app import TOKEN, TOKEN_PATH
        MEDIA["image"] = synthetic_image()
        if {"voice", "media"} & set(options.workloads):
            MEDIA["voice"] = synthetic_speech(folder)
        gpu = GpuMemory()
        try:
            model = subprocess.Popen(
                [options.server, "-m", MODEL / "Qwen3VL-4B-Instruct-Q4_K_M.gguf", "--mmproj", MODEL / "mmproj-Qwen3VL-4B-Instruct-Q8_0.gguf",
                 "--host", "127.0.0.1", "--port", "8099", "-c", str(4096 * options.slots), "-np", str(options.slots),
                 "--api-key-file", TOKEN_PATH, "--no-webui", "--log-disable"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            processes.append(model)
            wait_for(lambda: httpx.get("http://127.0.0.1:8099/health", trust_env=False).status_code == 200, model)
            chat = subprocess.Popen([sys.executable, "-m", "uvicorn", "backend.conversation:app", "--host", "127.0.0.1", "--port", "8100",
                                     "--no-access-log", "--log-level", "warning"], cwd=ROOT)
            processes.append(chat)
            wait_for(lambda: port_open(8100), chat)
            gpu.start()
            warmup = User("warmup", TOKEN)
            warmup.ask(*MODEL_CHAT[0])
            if "voice" in MEDIA:
                warmup.transcribe()
            report = dict(
                commit=subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
                date=time.strftime("%Y-%m-%d"), system=platform.platform(), slots=options.slots, rounds=options.rounds, stages=[])
            for workload in options.workloads:
                for count in options.users:
                    report["stages"].append(stage(workload, count, options.rounds, TOKEN))
                    print(json.dumps(report["stages"][-1]), flush=True)
            report["peak_gpu_memory_mib_all_programs"] = gpu.peak
            options.output.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
        finally:
            gpu.done.set()
            for process in reversed(processes):
                process.terminate()
                process.wait(20)


if __name__ == "__main__":
    main()
