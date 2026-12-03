"""Bound HTTP request bodies before framework parsing."""

from ipaddress import ip_address

from starlette.requests import Request
from starlette.responses import JSONResponse


class LoopbackOnly:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            request = Request(scope)
            peer = request.client.host if request.client else ""
            try:
                local = ip_address(peer).is_loopback
            except ValueError:
                local = False
            if not local or request.url.hostname not in {"localhost", "127.0.0.1", "::1"}:
                await JSONResponse({"detail": "Research API requires a loopback connection."}, status_code=403)(scope, receive, send)
                return
        await self.app(scope, receive, send)


class RequestSizeLimit:
    def __init__(self, app, limit=8 * 1024 * 1024, path_limits=None):
        self.app = app
        self.limit = limit
        self.path_limits = path_limits or {}

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] in {"GET", "HEAD", "OPTIONS"}:
            await self.app(scope, receive, send)
            return

        async def reject():
            await JSONResponse({"detail": "Request body too large."}, status_code=413)(scope, receive, send)

        limit = self.path_limits.get(scope["path"].rstrip("/"), self.limit)
        if any(name == b"content-length" and value.isdigit() and
               (len(value.lstrip(b"0")) > 10 or int(value.lstrip(b"0") or b"0") > limit)
               for name, value in scope["headers"]):
            await reject()
            return

        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            if len(body) + len(chunk) > limit:
                await reject()
                return
            body.extend(chunk)
            if not message.get("more_body"):
                break

        async def replay():
            nonlocal body
            if body is None:
                return await receive()
            data, body = bytes(body), None
            return {"type": "http.request", "body": data, "more_body": False}

        await self.app(scope, replay, send)
