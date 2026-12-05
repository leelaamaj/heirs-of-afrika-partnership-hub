from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.orm.exc import StaleDataError

from . import auth, deliverables, partnerships, recaps, reporting

app = FastAPI(title="Partnership Hub API")
for feature in (auth, partnerships, deliverables, reporting, recaps):
    app.include_router(feature.router)


@app.middleware("http")
async def response_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.exception_handler(RequestValidationError)
async def validation_error(_request, error):
    return JSONResponse(
        {"detail": [{"loc": item["loc"], "msg": item["msg"]} for item in error.errors()]},
        status_code=422,
    )


@app.exception_handler(StaleDataError)
async def stale_record(_request, _error):
    return JSONResponse({"detail": "This record changed. Reload it before saving."}, status_code=409)


@app.get("/api/health")
def health():
    return {"status": "ok"}
