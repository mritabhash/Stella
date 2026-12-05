"""Speech to text with one resident model, one recording at a time, in the order they arrive.

The model runs in a worker process in the AI environment, started on the first recording and kept
for the next ones. Recordings that arrive while it is busy wait their turn instead of being refused.
"""
import asyncio
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKER = (str(ROOT / ".ai-venv/Scripts/python.exe"), str(ROOT / "scripts/transcribe_clip.py"), "--serve")
# One recording is transcribed while up to five wait. A 6-second clip takes about 4 seconds on
# the CPU, so the last one waits about 25 seconds. More than that are refused with 429.
HELD = 6
TIMEOUT = 120


class Busy(Exception):
    """Too many recordings are already waiting."""


class Unreadable(Exception):
    """The recording could not be decoded, or was too long."""


class Failed(Exception):
    """The worker stopped or did not answer. It is started again for the next recording."""


class Transcriber:
    def __init__(self, command=WORKER, held=HELD, timeout=TIMEOUT):
        self.command, self.held, self.timeout = command, held, timeout
        self.lock, self.count, self.sequence, self.process = asyncio.Lock(), 0, 0, None

    async def transcribe(self, audio: bytes) -> dict:
        if self.count >= self.held:
            raise Busy()
        self.count += 1
        try:
            async with self.lock:
                return await self.run(audio)
        finally:
            self.count -= 1

    async def run(self, audio):
        self.sequence += 1
        try:
            if self.process is None or self.process.returncode is not None:
                self.process = await asyncio.create_subprocess_exec(
                    *self.command, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.DEVNULL, limit=1 << 20)
            self.process.stdin.write(struct.pack(">II", self.sequence, len(audio)) + audio)
            await self.process.stdin.drain()
            line = await asyncio.wait_for(self.process.stdout.readline(), self.timeout)
            reply = json.loads(line) if line else None
        except (TimeoutError, asyncio.CancelledError):
            # The worker may still answer this recording later, so it must not serve the next one.
            self.stop()
            raise
        except (OSError, ValueError) as error:  # It could not start, a pipe broke or the reply was garbled.
            self.stop()
            raise Failed() from error
        if not reply or reply.get("id") != self.sequence:
            self.stop()
            raise Failed()
        if "error" in reply:
            raise Unreadable(reply["error"])
        return {"text": reply["text"], "language": reply["language"]}

    def stop(self):
        if self.process and self.process.returncode is None:
            self.process.kill()
        self.process = None
