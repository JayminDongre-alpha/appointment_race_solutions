import logging
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.api.exceptions import register_exception_handlers
from app.api.routers import appointments_router, requests_router, users_router
from app.db.connection import init_db
from app.domain import events
from app.services import history_listener

logging.basicConfig(level=logging.INFO)

BASE_DIR = Path(__file__).parent
templates = Jinja2Templates(directory=str(BASE_DIR / "web" / "templates"))

app = FastAPI(title="Patient Portal")

register_exception_handlers(app)
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "web" / "static")), name="static")

app.include_router(users_router.router)
app.include_router(appointments_router.router)
app.include_router(requests_router.router)


@app.on_event("startup")
def on_startup() -> None:
    init_db()
    # Observer wiring: the confirm/reschedule/cancel commands don't know this
    # subscriber exists - they just emit events inside their transaction.
    events.subscribe(history_listener.on_appointment_event)


@app.get("/")
def dashboard(request: Request):
    return templates.TemplateResponse("dashboard.html", {"request": request})
