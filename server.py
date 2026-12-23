import os
import asyncio
import httpx
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

APP_TOKEN = os.getenv("AGIPROTO_TOKEN", "")
app = FastAPI()

class AskReq(BaseModel):
    message: str
    provider: str = "all"

async def ask_gemini(client: httpx.AsyncClient, message: str) -> str:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return "Error: GEMINI_API_KEY not configured"
    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {"contents": [{"parts": [{"text": message}]}]}
    resp = await client.post(url, params={"key": api_key}, json=payload, timeout=30.0)
    resp.raise_for_status()
    data = resp.json()
    return data["candidates"][0]["content"]["parts"][0]["text"]

async def ask_openai(client: httpx.AsyncClient, message: str) -> str:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return "Error: OPENAI_API_KEY not configured"
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    resp = await client.post(
        "https://api.openai.com/v1/chat/completions",
        headers={"Authorization": f"Bearer {api_key}"},
        json={"model": model, "messages": [{"role": "user", "content": message}]},
        timeout=30.0,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]

async def ask_claude(client: httpx.AsyncClient, message: str) -> str:
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        return "Error: ANTHROPIC_API_KEY not configured"
    model = os.getenv("ANTHROPIC_MODEL", "claude-3-5-haiku-latest")
    resp = await client.post(
        "https://api.anthropic.com/v1/messages",
        headers={
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
        },
        json={
            "model": model,
            "max_tokens": 512,
            "messages": [{"role": "user", "content": message}],
        },
        timeout=30.0,
    )
    resp.raise_for_status()
    return resp.json()["content"][0]["text"]

@app.post("/ask")
async def ask(req: AskReq, authorization: str | None = Header(default=None)):
    if APP_TOKEN and authorization != f"Bearer {APP_TOKEN}":
        raise HTTPException(status_code=401, detail="Unauthorized")

    async with httpx.AsyncClient() as client:
        if req.provider == "gemini":
            try:
                return {"gemini": await ask_gemini(client, req.message)}
            except Exception as exc:
                return {"gemini": f"Error: {exc}"}
        if req.provider == "openai":
            try:
                return {"openai": await ask_openai(client, req.message)}
            except Exception as exc:
                return {"openai": f"Error: {exc}"}
        if req.provider == "claude":
            try:
                return {"claude": await ask_claude(client, req.message)}
            except Exception as exc:
                return {"claude": f"Error: {exc}"}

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
if resp.is_error:
    print(f"GEMINI_ERR {resp.status_code}: {resp.text}", flush=True)
resp.raise_for_status()@app.get("/health")
def health():
    return {"ok": True}
if resp.is_error:
    print(f"GEMINI_ERR {resp.status_code}: {resp.text}", flush=True)
resp.raise_for_status()