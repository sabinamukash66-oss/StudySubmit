from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.datastructures import Headers

from app.database.db import initialize
from app.routers import activity, assignments, auth, items, learning, submissions, users
from app.security.access import Database
from app.services.validation import describe_validation
from sqlalchemy import text


@asynccontextmanager
async def lifespan(app):
    initialize()
    yield


class RequestSizeLimit:
    limit = 11 * 1024 * 1024

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] not in {"POST", "PUT"}:
            await self.app(scope, receive, send)
            return
        headers = Headers(scope=scope)
        length = headers.get("content-length", "")
        error = JSONResponse({"detail": "Сұрау тым үлкен"}, status_code=413)
        if length.isdecimal() and int(length) > self.limit:
            await error(scope, receive, send)
            return
        chunks = []
        size = 0
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            size += len(chunk)
            if size > self.limit:
                await error(scope, receive, send)
                return
            if chunk:
                chunks.append(chunk)
            if not message.get("more_body"):
                break
        body = b"".join(chunks)

        async def replay():
            nonlocal body
            if body is None:
                return await receive()
            message = {"type": "http.request", "body": body, "more_body": False}
            body = None
            return message

        await self.app(scope, replay, send)


app = FastAPI(title="StudySubmit", version="1.0.0", lifespan=lifespan)
app.add_middleware(RequestSizeLimit)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    if request.url.path.startswith("/auth"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, error: RequestValidationError):
    fields = [
        {"path": entry["loc"], "type": entry["type"], "message": describe_validation(entry)}
        for entry in error.errors()
    ]
    invalid_json = any(field["type"] == "json_invalid" for field in fields)
    detail = "JSON пішімі қате" if invalid_json else fields[0]["message"]
    return JSONResponse(status_code=400 if invalid_json else 422, content={"detail": detail, "fields": fields})


@app.get("/health")
def health(database: Database):
    database.exec(text("SELECT 1")).one()
    return {"status": "ok"}


for router in (auth.router, activity.router, assignments.router, items.router, submissions.router, learning.router, users.router):
    app.include_router(router)
