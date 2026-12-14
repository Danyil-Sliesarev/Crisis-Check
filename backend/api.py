
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from functools import partial
from typing import Literal
from xml.etree.ElementTree import ParseError

import httpx

from pathlib import Path
from contextlib import contextmanager

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field

from .core import accounts
from .core.storage import Storage
from .core.local_notices import (
    PLANNED_WATER_URL, TRAFFIC_URL, WATER_URL, traffic_notices, water_notices,
)
from .core.verification import check_message, normalize_text
from .core.weather import weather_snapshot


BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE = BASE_DIR / "data" / "crisischeck.db"

app = FastAPI(title="CrisisCheck")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_methods=["GET", "POST"],
    allow_headers=["*"]
)


@app.exception_handler(RequestValidationError)
async def handle_validation_error(request: Request, error: RequestValidationError):
    if request.url.path in {"/api/register", "/api/login"}:
        return JSONResponse(
            status_code=422,
            content={"detail": "Skontrolujte používateľské meno a heslo."},
        )
    return await request_validation_exception_handler(request, error)


@contextmanager
def get_storage():
    db = Storage(DATABASE)

    try:
        yield db
    finally:
        db.close()


class CheckRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    district: str = Field(default="", max_length=60)


@app.get("/api/health")
def health():
    return {"ok": True}


def load_weather():
    try:
        return weather_snapshot()
    except (httpx.HTTPError, ParseError, ValueError) as error:
        raise HTTPException(
            status_code=503,
            detail="Zdroj výstrah MeteoAlarm je dočasne nedostupný. Skúste otvoriť oficiálny zdroj."
        ) from error


def weather_notices() -> list[dict]:
    return [
        {
            **item,
            "description": item.get("event") or item["title"],
            "category": "Počasie",
            "status": "Potvrdené",
            "source_name": "MeteoAlarm · EUMETNET",
        }
        for item in weather_snapshot()["warnings"]
    ]


NoticeScope = Literal["all", "weather", "local"]


def collect_notices(scope: NoticeScope = "all") -> dict:
    now = datetime.now(timezone.utc)
    sources = (
        ("MeteoAlarm", "https://meteoalarm.org?region=SK", weather_notices),
        ("Mesto Košice", TRAFFIC_URL, partial(traffic_notices, now)),
        ("VVS · poruchy", WATER_URL, partial(water_notices, now, WATER_URL)),
        ("VVS · plánované odstávky", PLANNED_WATER_URL, partial(water_notices, now, PLANNED_WATER_URL)),
    )
    if scope == "weather":
        sources = sources[:1]
    elif scope == "local":
        sources = sources[1:]

    notices, statuses = [], []
    with ThreadPoolExecutor(max_workers=len(sources)) as executor:
        tasks = [executor.submit(loader) for _, _, loader in sources]
        for (name, url, _), task in zip(sources, tasks):
            try:
                notices.extend(task.result())
                status = "ok"
            except (httpx.HTTPError, ParseError, ValueError):
                status = "unavailable"
            statuses.append({"name": name, "url": url, "status": status})
    return {"fetched_at": now.isoformat(), "warnings": notices, "sources": statuses}


def active_catalog() -> dict:
    snapshot = collect_notices()
    if all(source["status"] == "unavailable" for source in snapshot["sources"]):
        raise HTTPException(status_code=503, detail="Zdroje oznámení sú dočasne nedostupné.")
    return snapshot


def district_key(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", normalize_text(name))


def matches_district(region: str, district: str) -> bool:
    selected = district_key(district)
    value = district_key(region)
    if not selected or value == selected:
        return True
    if selected == "kosice":
        return re.fullmatch(r"kosice(?:i|ii|iii|iv)", value) is not None
    if selected == "bratislava":
        return re.fullmatch(r"bratislava(?:i|ii|iii|iv|v)", value) is not None
    return False


def catalog_rows(snapshot: dict, district: str = "") -> list[dict]:
    return [
        {
            "title": item["title"],
            "description": item["description"],
            "region": item["region"],
            "category": item["category"],
            "source_name": item["source_name"],
            "source_url": item["source_url"],
            "status": item["status"],
            "published_at": item.get("updated_at", ""),
        }
        for item in snapshot["warnings"]
        if matches_district(item["region"], district)
    ]


@app.get("/api/notices")
def get_notices(scope: NoticeScope = "all"):
    return collect_notices(scope)


@app.get("/api/alerts")
def get_alerts(
    q: str = Query("", max_length=200),
    category: str = Query("Všetky", max_length=100)
):
    alerts = catalog_rows(active_catalog())
    keywords = re.findall(r"\w+", normalize_text(q))
    results = []
    for item in alerts:
        if category not in ("Všetky", item["category"]):
            continue
        text = normalize_text(" ".join((item["title"], item["description"], item["region"])))
        if all(word in text for word in keywords):
            results.append(item)
    return results


@app.post("/api/check")
def check(body: CheckRequest, request: Request):
    if not body.message.strip():
        raise HTTPException(status_code=400, detail="Zadajte text správy.")
    snapshot = active_catalog()
    catalog = catalog_rows(snapshot, body.district)
    with get_storage() as db:
        try:
            user = accounts.session_user(db, request.cookies.get(accounts.COOKIE_NAME))
            user_id = user["id"] if user else None
            match, score = check_message(db, body.message, user_id=user_id, catalog=catalog)
        except ValueError as error:
            raise HTTPException(
                status_code=400,
                detail=str(error)
            ) from error

        if match is None:
            result = "not_found"
        else:
            result = "matched"

        return {
            "match": match,
            "similarity": round(score, 3),
            "result": result,
            "disclaimer": "Výsledok vychádza z porovnania dostupných záznamov.",
            "unavailable_sources": [
                source["name"] for source in snapshot["sources"] if source["status"] == "unavailable"
            ],
        }


def set_login(db: Storage, user_id: int, request: Request, response: Response) -> None:
    accounts.delete_session(db, request.cookies.get(accounts.COOKIE_NAME))
    response.set_cookie(
        accounts.COOKIE_NAME, accounts.create_session(db, user_id),
        max_age=accounts.SESSION_SECONDS, httponly=True, samesite="strict",
        secure=request.url.scheme == "https",
    )


@app.post("/api/register", status_code=201)
def register(body: accounts.Registration, request: Request, response: Response):
    with get_storage() as db:
        try:
            user_id = accounts.register(db, body)
        except ValueError as error:
            raise HTTPException(status_code=409, detail=str(error)) from error
        set_login(db, user_id, request, response)
    return {"username": body.username.lower()}


@app.post("/api/login")
def login(body: accounts.Login, request: Request, response: Response):
    with get_storage() as db:
        user = accounts.authenticate(db, body)
        if user is None:
            raise HTTPException(status_code=401, detail="Nesprávne prihlasovacie údaje.")
        set_login(db, user["id"], request, response)
    return {"username": user["username"]}


@app.post("/api/logout")
def logout(request: Request, response: Response):
    with get_storage() as db:
        accounts.delete_session(db, request.cookies.get(accounts.COOKIE_NAME))
    response.delete_cookie(accounts.COOKIE_NAME)
    return {"ok": True}


@app.get("/api/account")
def account(request: Request, response: Response):
    response.headers["Cache-Control"] = "no-store"
    with get_storage() as db:
        user = accounts.session_user(db, request.cookies.get(accounts.COOKIE_NAME))
        return {"username": user["username"] if user else None}


@app.get("/api/history")
def get_history(request: Request, response: Response):
    with get_storage() as db:
        user = accounts.session_user(db, request.cookies.get(accounts.COOKIE_NAME))
        if user is None:
            raise HTTPException(status_code=401, detail="Prihláste sa na zobrazenie histórie.")
        response.headers["Cache-Control"] = "no-store"
        history = db.history(user["id"])
        return [dict(item) for item in history]


@app.get("/api/weather")
def live_weather():
    return load_weather()
