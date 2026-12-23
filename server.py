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
    model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    headers = {"x-goog-api-key": api_key}
    payload = {"contents": [{"parts": [{"text": message}]}]}
    resp = await client.post(url, headers=headers, json=payload, timeout=30.0)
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
            "claude": str(cld) if isinstanfrom collections import OrderedDict
import ast
import operator
import re
import time

CACHE_TTL_SECONDS = 300
CACHE_MAX_SIZE = 256
_response_cache: OrderedDict[str, tuple[float, str]] = OrderedDict()_SAFE_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
}

FAQ_ANSWERS = {
    "ping": "pong",
    "health": "OK",
    "endpoint": "https://agiproto-cloud.onrender.com/ask",
}

def _eval_math(expr: str) -> str | None:
    cleaned = expr.strip()
    if not re.fullmatch(r"[0-9+\-*/().\s]+", cleaned):
        return None
    try:
        node = ast.parse(cleaned, mode="eval").body
    except SyntaxError:
        return None

    def _walk(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in _SAFE_OPS:
            left = _walk(n.left)
            right = _walk(n.right)
            if isinstance(n.op, ast.Pow) and abs(right) > 100:
                raise ValueError("Exponent too large")
            return _SAFE_OPS[type(n.op)](left, right)
        if isinstance(n, ast.UnaryOp) and type(n.op) in _SAFE_OPS:
            return _SAFE_OPS[type(n.op)](_walk(n.operand))
        raise ValueError("Unsupported expression")

    try:
        result = _walk(node)
        return str(result)
    except Exception:
        return None

def fast_answer(message: str) -> str | None:
    norm = " ".join(message.lower().strip().split())
    if norm in FAQ_ANSWERS:
        return FAQ_ANSWERS[norm]
    if norm.startswith("calc "):
        return _eval_math(norm[5:])
    return _eval_math(norm)ce(cld, Exception) else cld,
        }def _cache_get(key: str) -> str | None:
    item = _response_cache.get(key)
    if not item:
        return None
    expires_at, value = item
    if time.monotonic() > expires_at:
        _response_cache.pop(key, None)
        return None
    _response_cache.move_to_end(key)
    return value

def _cache_set(key: str, value: str) -> None:
    _response_cache[key] = (time.monotonic() + CACHE_TTL_SECONDS, value)
    _response_cache.move_to_end(key)
    while len(_response_cache) > CACHE_MAX_SIZE:
        _response_cache.popitem(last=False)
instant = fast_answer(req.message)
if instant is not None:
    return {"gemini": instant, "source": "local"}

cache_key = f"{req.provider}:{' '.join(req.message.lower().split())}"
cached = _cache_get(cache_key)
if cached is not None:
    return {"gemini": cached, "source": "cache"}

reply = await ask_gemini(client, req.message)
if not reply.startswith("Error:"):
    _cache_set(cache_key, reply)
return {"gemini": reply, "source": "gemini"}
