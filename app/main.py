"""FastAPI app: chat API, embeddable widget, WhatsApp webhook and admin endpoints."""

import hmac
import json
import logging
import time
from collections import defaultdict, deque
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import whatsapp
from .bot import answer
from .config import settings
from .knowledge import KnowledgeBase
from .pages import demo_page

logging.basicConfig(level=logging.INFO)

app = FastAPI(title="AI Support Chatbot", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)
STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

kb = KnowledgeBase().load_dir(settings.knowledge_dir)

RATE_LIMIT, RATE_WINDOW = 20, 60.0
_hits: dict[str, deque] = defaultdict(deque)


def _rate_limited(key: str) -> bool:
    now = time.monotonic()
    window = _hits[key]
    while window and now - window[0] > RATE_WINDOW:
        window.popleft()
    if len(window) >= RATE_LIMIT:
        return True
    window.append(now)
    return False


def _require_admin(request: Request) -> None:
    if not settings.admin_token:
        raise HTTPException(403, "Set ADMIN_TOKEN to enable admin endpoints.")
    given = request.headers.get("x-admin-token") or request.query_params.get("token") or ""
    if not hmac.compare_digest(given, settings.admin_token):
        raise HTTPException(401, "Invalid or missing admin token.")


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    history: list[dict] = Field(default_factory=list, max_length=40)


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return demo_page(settings.business_name, settings.bot_name)


@app.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "ai_enabled": settings.ai_enabled,
        "chunks": len(kb.chunks),
        "whatsapp": settings.whatsapp_enabled,
    }


@app.post("/api/chat")
def chat(body: ChatIn, request: Request) -> dict:
    ip = request.client.host if request.client else "unknown"
    if _rate_limited(ip):
        raise HTTPException(429, "You're sending messages too fast. Please wait a moment.")
    reply = answer(kb, body.message, body.history)
    return {"answer": reply.answer, "sources": reply.sources, "handoff": reply.handoff}


@app.post("/api/reload")
def reload_knowledge(request: Request) -> dict:
    """Re-read the knowledge folder after you add or edit documents."""
    _require_admin(request)
    kb.load_dir(settings.knowledge_dir)
    return {"ok": True, "chunks": len(kb.chunks)}


@app.get("/api/unanswered")
def unanswered(request: Request) -> list[dict]:
    """Questions the bot could not answer: your to-do list for new help content."""
    _require_admin(request)
    path = Path(settings.unanswered_log)
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()[-500:]
    return [json.loads(line) for line in lines if line.strip()]


# --- WhatsApp Cloud API -------------------------------------------------------------
@app.get("/whatsapp", response_class=PlainTextResponse)
def whatsapp_verify(request: Request) -> str:
    params = request.query_params
    if (
        settings.whatsapp_enabled
        and params.get("hub.mode") == "subscribe"
        and hmac.compare_digest(params.get("hub.verify_token", ""), settings.whatsapp_verify_token)
    ):
        return params.get("hub.challenge", "")
    raise HTTPException(403, "Verification failed")


def _reply_on_whatsapp(sender: str, text: str) -> None:
    if _rate_limited(f"wa:{sender}"):
        return
    reply = answer(kb, text)
    whatsapp.send_text(sender, reply.answer)


@app.post("/whatsapp")
async def whatsapp_incoming(request: Request, background: BackgroundTasks) -> dict:
    if not settings.whatsapp_enabled:
        raise HTTPException(404, "WhatsApp is not configured")
    raw = await request.body()
    if not whatsapp.signature_ok(raw, request.headers.get("x-hub-signature-256")):
        raise HTTPException(401, "Bad signature")
    for sender, text in whatsapp.extract_text_messages(json.loads(raw or b"{}")):
        if text.strip():
            background.add_task(_reply_on_whatsapp, sender, text)
    return {"ok": True}  # answer Meta fast; replies are sent in the background
