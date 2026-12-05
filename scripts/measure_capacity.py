"""Measure how Stella's chat behaves with several simultaneous users.

Starts its own language model and chat service on loopback with a temporary account database and
synthetic users, then stops them. Reserve the GPU first:

    python scripts/agents/coordinate.py gpu TASK --agent NAME --note "Capacity" -- ^
        .venv/Scripts/python.exe scripts/measure_capacity.py --server PATH/llama-server.exe --output FILE
"""
import argparse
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
# Calculations and sourced definitions, which never use the model.
FAST = [("What is today's tithi in Kolkata?", False), ("What is a nakshatra?", False),
        ("What is my current dasha?", True), ("করণ মানে কী?", False)]
# Ordinary conversation, which always does.
MODEL_CHAT = [("I had a long day at work. Can we talk for a bit?", False), ("আজ মনটা ভালো নেই। একটু কথা বলবে?", False),
              ("Suggest three quiet things to do on a rainy evening.", False), ("Ami notun shohore eshechi, bhalo lagche na.", False)]
# A conversation already under way, asking for an answer near the 320-token limit.
LONG_CHAT = [("Write me a detailed story of about 300 words about a lost kite in a monsoon town.", False),
             ("Describe a whole imaginary Sunday in the hills for me, hour by hour, in about 300 words.", False)]
EARLIER = [dict(role=role, content=f"{n}. {text}") for n, (role, text) in enumerate([
    ("user", "I moved to a small town last month and I am still getting used to how quiet the evenings are. " * 3),
    ("assistant", "Quiet evenings can feel strange at first. A short walk or a little music may help you settle into them. " * 3)] * 3)]
WORKLOADS = {"fast": FAST, "model": MODEL_CHAT, "long": LONG_CHAT, "mixed": [q for pair in zip(FAST, MODEL_CHAT) for q in pair]}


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
        earlier = EARLIER if (question, personal) in LONG_CHAT else []
        body = dict(messages=[*earlier, dict(role="user", content=question)], language="en", conversation_id=self.thread)
        if personal:
            body["profile_id"] = self.profile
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

    def history_is_own(self):
        saved = self.call("GET", f"/characters/stella/conversations/{self.thread}")["messages"]
        return [m["content"] for m in saved if m["role"] == "user"] == self.sent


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
            question, personal = questions[(index + step) % len(questions)]
            rows.append(users[index].ask(question, personal, "fast" if (question, personal) in FAST else "model"))
        return rows
    start = time.perf_counter()
    with ThreadPoolExecutor(count) as pool:
        rows = [row for result in pool.map(run, range(count)) for row in result]
    seconds = time.perf_counter() - start
    time.sleep(.5)  # The last turns are saved just after their replies end.
    result = dict(workload=workload, users=count, seconds=round(seconds, 1), answers_per_minute=round(
        60 * sum(r["status"] == 200 for r in rows) / seconds, 1), histories_correct=all(u.history_is_own() for u in users))
    for kind in ("fast", "model"):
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
    parser.add_argument("--workloads", nargs="+", choices=WORKLOADS, default=list(WORKLOADS))
    parser.add_argument("--rounds", type=int, default=4)
    options = parser.parse_args()
    if port_open(8099) or port_open(8100):
        sys.exit("Port 8099 or 8100 is in use. Stop the running Stella services first.")
    processes = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        os.environ["STELLA_ACCOUNTS_DB"] = str(Path(folder) / "capacity.sqlite")
        sys.path.insert(0, str(ROOT))
        from backend.app import TOKEN, TOKEN_PATH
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
            User("warmup", TOKEN).ask(*MODEL_CHAT[0], "model")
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
