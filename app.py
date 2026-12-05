#!/usr/bin/env python3
"""AI chatbot with a deterministic offline fallback.

Project #41 - Manzi's 100 GitHub Projects Roadmap
"""
from __future__ import annotations

import ast
import json
import os
import re
import urllib.request
from datetime import datetime
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

BASE_DIR = Path(__file__).resolve().parent
app = Flask(__name__, static_folder=str(BASE_DIR / "static"))

GREETING_RE = re.compile(
    r"^(hi|hello|hey|yo|muraho|good (morning|afternoon|evening))\b", re.I
)
HELP_RE = re.compile(r"\b(help|what can you do|commands|capabilities)\b", re.I)
TIME_RE = re.compile(r"\b(time|date|day is it|today)\b", re.I)
THANKS_RE = re.compile(r"\b(thanks|thank you|murakoze)\b", re.I)
BYE_RE = re.compile(r"\b(bye|goodbye|see you|murabeho)\b", re.I)
MATH_CHARS_RE = re.compile(r"^[\d\s+\-*/().%^]+$")
MATH_PREFIX_RE = re.compile(r"^(what is|what's|calculate|compute|solve|eval)\s+", re.I)

ALLOWED_NODES = (
    ast.Expression,
    ast.BinOp,
    ast.UnaryOp,
    ast.Constant,
    ast.Add,
    ast.Sub,
    ast.Mult,
    ast.Div,
    ast.Pow,
    ast.Mod,
    ast.FloorDiv,
    ast.USub,
    ast.UAdd,
)


def safe_math(expression: str) -> float | int:
    """Evaluate a pure arithmetic expression without names or calls."""
    cleaned = expression.strip().replace("^", "**")
    if not MATH_CHARS_RE.match(cleaned) or not re.search(r"\d", cleaned):
        raise ValueError("not an arithmetic expression")
    tree = ast.parse(cleaned, mode="eval")
    for node in ast.walk(tree):
        if not isinstance(node, ALLOWED_NODES):
            raise ValueError("unsupported expression")
    value = eval(compile(tree, "<math>", "eval"), {"__builtins__": {}}, {})
    if isinstance(value, complex) or isinstance(value, bool):
        raise ValueError("unsupported result")
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def extract_math(message: str) -> str | None:
    """Pull a pure arithmetic expression out of a short question."""
    text = MATH_PREFIX_RE.sub("", message.strip()).rstrip("?").strip()
    if MATH_CHARS_RE.match(text) and re.search(r"\d", text) and re.search(r"[+\-*/%^]", text):
        return text
    return None


def detect_intent(message: str) -> str:
    text = message.strip()
    if not text:
        return "empty"
    if GREETING_RE.search(text) and len(text.split()) <= 4:
        return "greeting"
    if HELP_RE.search(text):
        return "help"
    if extract_math(text):
        return "math"
    if TIME_RE.search(text):
        return "time"
    if THANKS_RE.search(text):
        return "thanks"
    if BYE_RE.search(text):
        return "goodbye"
    return "unknown"


def offline_reply(message: str) -> tuple[str, str]:
    """Return (intent, reply) using rules only."""
    intent = detect_intent(message)
    text = message.strip()
    if intent == "empty":
        return intent, "Please type a message."
    if intent == "greeting":
        return intent, "Hello! I am the offline assistant. Ask me for help, math, or the time."
    if intent == "help":
        return intent, (
            "I can do four things without a network: greet you, evaluate math "
            "such as 12 * (3 + 1), tell you the local date and time, and explain "
            "my commands. With OPENAI_API_KEY set I can also answer free-form questions."
        )
    if intent == "math":
        try:
            expression = extract_math(text) or text
            value = safe_math(expression)
            return intent, f"{expression} = {value}"
        except (ValueError, SyntaxError, ZeroDivisionError, OverflowError):
            return "math", "I could not evaluate that expression. Try something like (2 + 3) * 4."
    if intent == "time":
        now = datetime.now()
        return intent, "It is " + now.strftime("%Y-%m-%d %H:%M:%S") + " local time."
    if intent == "thanks":
        return intent, "You are welcome!"
    if intent == "goodbye":
        return intent, "Goodbye! Come back any time."
    return intent, (
        "I do not have an offline answer for that. Try 'help', a math expression, "
        "or ask for the time."
    )


def call_llm(message: str, history: list[dict] | None = None) -> str | None:
    """Call an OpenAI-compatible API when a key is configured."""
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return None
    base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    messages = [
        {"role": "system", "content": "You are a concise, friendly assistant. Reply in plain text."}
    ]
    for turn in (history or [])[-10:]:
        role = turn.get("role")
        content = turn.get("content")
        if role in ("user", "assistant") and isinstance(content, str):
            messages.append({"role": role, "content": content})
    messages.append({"role": "user", "content": message})
    payload = json.dumps({"model": model, "messages": messages, "temperature": 0.7}).encode("utf-8")
    req = urllib.request.Request(
        base + "/chat/completions",
        data=payload,
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + api_key},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as response:
            data = json.load(response)
        return data["choices"][0]["message"]["content"].strip()
    except Exception:
        return None


@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.post("/api/chat")
def chat():
    data = request.get_json(silent=True) or {}
    message = data.get("message", "")
    if not isinstance(message, str) or not message.strip():
        return jsonify({"error": "message is required"}), 400

    intent, reply = offline_reply(message)
    source = "offline"
    if intent == "unknown":
        llm_reply = call_llm(message, data.get("history"))
        if llm_reply:
            reply = llm_reply
            source = "llm"
    return jsonify({"reply": reply, "intent": intent, "source": source})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")), debug=False)