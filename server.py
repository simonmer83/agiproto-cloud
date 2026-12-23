import asyncio
import os
from typing import Literal
import httpx
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

APP_TOKEN = os.environ["AGIPROTO_TOKEN"]
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
ANTHROPIC_MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-3-5-sonnet-latest")

app = FastAPI()

class AskReq(BaseModel):
    message: str
    provider: Literal["gemini", "openai", "claude", "all"] = "all"

def check_auth(authorization: str | None):
    if authorization != f"Bearer {APP_TOKEN}":
        raise HTTPException(status_code=401, detail="Unauthorized")

async def ask_gemini(client: httpx.AsyncClient, message: str) -> str:
    if not GEMINI_API_KEY:
        return "[skipped: GEMINI_API_KEY not set]"
    r = await client.post(
        "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
        headers={"Authorization": f"Bearer {GEMINI_API_KEY}", "Content-Type": "application/json"},
        json={"model": GEMINI_MODEL, "messages": [{"role": "user", "content": message}]},
    )
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]

async def ask_openai(client: httpx.AsyncClient, message: str) -> str:
    if not OPENAI_API_KEY:
        return "[skipped: OPENAI_API_KEY not set]"
    r = await client.post(
        "https://api.openai.com/v1/chat/completions",
        headers={"Authorization": f"Bearer {OPENAI_API_KEY}", "Content-Type": "application/json"},
        json={"model": OPENAI_MODEL, "messages": [{"role": "user", "content": message}]},
    )
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]

async def ask_claude(client: httpx.AsyncClient, message: str) -> str:
    if not ANTHROPIC_API_KEY:
        return "[skipped: ANTHROPIC_API_KEY not set]"
    r = await client.post(
        "https://api.anthropic.com/v1/messages",
        headers={
            "x-api-key": ANTHROPIC_API_KEY,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        },
        json={
            "model": ANTHROPIC_MODEL,
            "max_tokens": 1024,
            "messages": [{"role": "user", "content": message}],
        },
    )
    r.raise_for_status()
    blocks = r.json().get("content", [])
    return "\n".join(b.get("text", "") for b in blocks if b.get("type") == "text")

@app.get("/health")
def health():
    return {"ok": True}

@app.post("/ask")
async def ask(req: AskReq, authorization: str | None = Header(default=None)):
    check_auth(authorization)
    async with httpx.AsyncClient(timeout=120) as client:
        if req.provider == "gemini":
            return {"gemini": await ask_gemini(client, req.message)}
        if req.provider == "openai":
            return {"openai": await ask_openai(client, req.message)}
        if req.provider == "claude":
            return {"claude": await ask_claude(client, req.message)}

        gem, oai, cld = await asyncio.gather(
            ask_gemini(client, req.message),
            ask_openai(client, req.message),
            ask_claude(client, req.message),
            return_exceptions=True,
        )
        return {
            "gemini": str(gem) if isinstance(gem, Exception) else gem,
            "openai": str(oai) if isinstance(oai, Exception) else oai,
            "claude": str(cld) if isinstance(cld, Exception) else cld,
        }
