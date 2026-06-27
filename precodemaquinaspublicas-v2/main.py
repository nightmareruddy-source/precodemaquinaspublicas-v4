from __future__ import annotations

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from starlette.requests import Request

from database import create_db, list_machines, count_machines
from fetcher import run_fetcher

APP_VERSION = "2.0.0-clean"

app = FastAPI(title="Preço de Máquinas Públicas V2", version=APP_VERSION)
templates = Jinja2Templates(directory="templates")

create_db()


@app.get("/")
def home():
    return {
        "ok": True,
        "projeto": "Preço de Máquinas Públicas V2",
        "versao": APP_VERSION,
        "rotas": ["/health", "/maquinas", "/tabela", "/rodar-fetcher"],
    }


@app.get("/health")
def health():
    return {"status": "ok", "versao": APP_VERSION, "total_registros": count_machines()}


@app.get("/maquinas")
def maquinas(q: str | None = None, limit: int = 500):
    return list_machines(term=q, limit=limit)


@app.get("/rodar-fetcher")
def rodar_fetcher():
    return run_fetcher()


@app.get("/tabela", response_class=HTMLResponse)
def tabela(request: Request):
    return templates.TemplateResponse("tabela.html", {"request": request, "versao": APP_VERSION})
