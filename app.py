"""Demo SRE agent: FastAPI + tool-calling loop against Aiven AI Gateway."""
import json
import os

from fastapi import FastAPI, HTTPException
from openai import OpenAI
from pydantic import BaseModel

from tools import REGISTRY, TOOLS

BASE_URL = os.environ.get("AIG_BASE_URL", "https://ai.aiven.io/v1")
API_KEY = os.environ.get("AIG_API_KEY", "")
MODEL = os.environ.get("AIG_MODEL", "aiven-model")  # swap live via env var
MAX_STEPS = 6

SYSTEM = (
    "You are an SRE assistant for a PostgreSQL database. Use the tools to gather "
    "evidence before answering. Be concise: state health (OK/WARN/CRIT), the key "
    "numbers, and one recommended action."
)

client = OpenAI(base_url=BASE_URL, api_key=API_KEY, timeout=60)
app = FastAPI(title="aig-sre-agent")


class Ask(BaseModel):
    question: str


@app.get("/healthz")
def healthz():
    return {"ok": True, "model": MODEL, "base_url": BASE_URL}


@app.post("/ask")
def ask(body: Ask):
    if not API_KEY:
        raise HTTPException(500, "AIG_API_KEY not set")
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": body.question},
    ]
    trace = []
    for _ in range(MAX_STEPS):
        # NOTE: do not send `store` (gateway rejected it in AIG-536).
        resp = client.chat.completions.create(
            model=MODEL, messages=messages, tools=TOOLS, tool_choice="auto"
        )
        msg = resp.choices[0].message
        if not msg.tool_calls:
            return {"model": resp.model, "answer": msg.content, "trace": trace,
                    "usage": resp.usage.model_dump() if resp.usage else None}
        messages.append(msg.model_dump(exclude_none=True))
        for call in msg.tool_calls:
            args = json.loads(call.function.arguments or "{}")
            try:
                result = REGISTRY[call.function.name](**args)
            except Exception as exc:  # surface tool errors to the model
                result = {"error": str(exc)}
            trace.append({"tool": call.function.name, "args": args})
            messages.append({"role": "tool", "tool_call_id": call.id,
                             "content": json.dumps(result, default=str)})
    raise HTTPException(500, "agent exceeded MAX_STEPS")
