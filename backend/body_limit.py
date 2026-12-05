"""Reject oversized request bodies before they are buffered for JSON parsing."""
from fastapi import HTTPException
from fastapi.responses import JSONResponse

# Chat may carry a 2.8 MB image data URL. Transcription streams audio and applies its own 8 MiB limit.
LIMIT = 3_500_000
STREAMED = {"/api/characters/stella/transcribe"}


class BodyLimit:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["path"] in STREAMED:
            return await self.app(scope, receive, send)
        declared = dict(scope["headers"]).get(b"content-length", b"0")
        if not declared.isdigit() or int(declared) > LIMIT:
            return await JSONResponse({"detail": "Request too large."}, 413)(scope, receive, send)
        size = 0

        async def limited():
            # Chunked requests declare no length, so count what actually arrives.
            nonlocal size
            message = await receive()
            size += len(message.get("body", b""))
            if size > LIMIT:
                # FastAPI re-raises its own HTTPException type from body parsing.
                raise HTTPException(413, "Request too large.")
            return message

        await self.app(scope, limited, send)
