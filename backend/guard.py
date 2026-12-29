"""Single-worker request limits and same-origin browser protections."""

import time
from collections import OrderedDict

from starlette.datastructures import Headers
from starlette.responses import JSONResponse

import extraction
import speech
from db import settings

LIMITS = {
    "/api/demo": 15,
    "/api/login": 10,
    "/api/register": 6,
    "/api/chat": 15,
    "/api/agent": 12,
    "/api/documents": 10,
    "/api/speech": 15,
    "/api/playback": 12,
    "/api/prioritize": 10,
}


class Window:
    def __init__(self):
        self.entries = OrderedDict()

    def allow(self, key, limit):
        now = time.monotonic()
        start, count = self.entries.pop(key, (now, 0))
        if now - start >= 60:
            start, count = now, 0
        self.entries[key] = (start, count + 1)
        if len(self.entries) > 8192:
            self.entries.popitem(last=False)
        return count < limit


class Guard:
    def __init__(self, app):
        self.app = app
        self.window = Window()

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        path = scope["path"].rstrip("/")
        headers = Headers(scope=scope)

        async def reject(status, message):
            return await JSONResponse(
                {"detail": message},
                status_code=status,
                headers={
                    "Cache-Control": "no-store",
                    **({"Retry-After": "60"} if status == 429 else {}),
                },
            )(scope, receive, send)

        if scope["method"] not in ("GET", "HEAD", "OPTIONS"):
            if headers.get("origin") and headers["origin"] not in settings.origins:
                return await reject(403, "Untrusted request origin.")
            ip = (scope.get("client") or ("local",))[0]
            if not self.window.allow((ip, "writes"), 120) or (
                path in LIMITS and not self.window.allow((ip, path), LIMITS[path])
            ):
                return await reject(429, "Too many requests. Retry in a minute.")
            limit = {
                "/api/documents": extraction.LIMIT + 65536,
                "/api/speech": speech.LIMIT + 65536,
            }.get(path, 2 * 1024 * 1024)
            size = headers.get("content-length", "0")
            if not size.isdecimal() or len(size) > 12 or int(size) > limit:
                return await reject(413, "Request too large.")
            # Bound chunked requests before multipart parsing or temporary file creation.
            if "content-length" not in headers or "transfer-encoding" in headers:
                body = bytearray()
                while True:
                    msg = await receive()
                    if msg["type"] == "http.disconnect":
                        return
                    body.extend(msg["body"])
                    if len(body) > limit:
                        return await reject(413, "Request too large.")
                    if not msg.get("more_body"):
                        break
                pending = True

                async def replay():
                    nonlocal pending
                    if pending:
                        pending = False
                        return {
                            "type": "http.request",
                            "body": bytes(body),
                            "more_body": False,
                        }
                    return await receive()

                return await self.app(scope, replay, send)
        return await self.app(scope, receive, send)
