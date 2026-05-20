"""Groq-backed LLM helpers (groq/compound): headline risk + CRO portfolio narrative."""

from __future__ import annotations

import asyncio
import json
import logging
import random
import re
from typing import Any, Dict, List, Tuple

from app.config import settings

logger = logging.getLogger(__name__)

_GROQ_MAX_PROMPT_CHARS = 12_000


def truncate_for_groq(text: str, max_chars: int = _GROQ_MAX_PROMPT_CHARS) -> str:
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 40] + "\n... (truncated for Groq TPM) ..."


def _strip_json_fence(text: str) -> str:
    t = text.strip()
    m = re.match(r"^```(?:json)?\s*([\s\S]*?)\s*```$", t, re.IGNORECASE)
    if m:
        return m.group(1).strip()
    return t


def _get_groq_client():
    key = (settings.groq_api_key or "").strip()
    if not key:
        return None
    from groq import Groq

    return Groq(api_key=key)


async def _groq_chat(
    *,
    system: str,
    user: str,
    temperature: float = 0.3,
    max_tokens: int = 1024,
) -> str:
    client = _get_groq_client()
    if not client:
        return ""

    user_content = truncate_for_groq(user)
    max_attempts = 4
    base_delay = 2.0

    for attempt in range(max_attempts):
        try:

            def _call() -> str:
                completion = client.chat.completions.create(
                    model=settings.groq_model_name,
                    messages=[
                        {"role": "system", "content": system},
                        {"role": "user", "content": user_content},
                    ],
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
                return (completion.choices[0].message.content or "").strip()

            return await asyncio.to_thread(_call)
        except Exception as exc:  # noqa: BLE001
            err = str(exc).lower()
            rate_limited = "429" in err or "quota" in err or "rate" in err
            if not rate_limited or attempt == max_attempts - 1:
                raise
            delay = base_delay * (2**attempt) + random.uniform(0, 1.0)
            await asyncio.sleep(delay)
    return ""


async def analyze_ticker_risk(ticker: str, headlines: List[str]) -> Tuple[str, float]:
    """
    Evaluate recent headlines for a single ticker via Groq.

    Returns ``(risk_summary, sentiment_score)`` with safe defaults on any failure.
    ``sentiment_score`` is in ``[-1.0, 1.0]``.
    """
    if not headlines or not (settings.groq_api_key or "").strip():
        return "", 0.0

    system = (
        "You are a concise equity risk analyst. Given news headlines for one ticker, "
        "respond with a JSON object only, keys: "
        '"risk_summary" (one short sentence, max ~200 chars), '
        '"sentiment_score" (number from -1.0 very negative to 1.0 very positive, 0 neutral). '
        "No markdown, no prose outside JSON."
    )
    hl_text = "\n".join(f"- {h}" for h in headlines[:10])

    try:
        raw = await _groq_chat(
            system=system,
            user=f"Ticker: {ticker}\nHeadlines:\n{hl_text}",
            temperature=0.2,
            max_tokens=256,
        )
        if not raw:
            return "", 0.0
        payload = json.loads(_strip_json_fence(raw))
        summary = str(payload.get("risk_summary") or "").strip()
        score_raw = payload.get("sentiment_score", 0.0)
        try:
            score = float(score_raw)
        except (TypeError, ValueError):
            score = 0.0
        score = max(-1.0, min(1.0, score))
        return summary, score
    except Exception as exc:  # noqa: BLE001
        logger.warning("Groq analyze_ticker_risk failed for %s: %s", ticker, exc)
        return "", 0.0


def _serialize_portfolio(portfolio_data: Dict[str, Any]) -> str:
    data = dict(portfolio_data)
    holdings = data.get("holdings")
    if isinstance(holdings, list) and len(holdings) > 200:
        data["holdings"] = holdings[:200]
        data["holdings_trimmed"] = True
    return truncate_for_groq(json.dumps(data, indent=2, default=str))


async def generate_portfolio_risk_report_groq(
    portfolio_data: Dict[str, Any],
) -> Tuple[str, str]:
    """
    Produce a two-paragraph markdown CRO brief via Groq.

    Returns ``(markdown, prompt_context)`` for UserHistory logging.
    """
    prompt_context = _serialize_portfolio(portfolio_data)
    if not (settings.groq_api_key or "").strip():
        return "", prompt_context

    system_msg = (
        "You are the Chief Risk Officer for a retail equity portfolio. "
        "You will receive JSON with holdings (sectors, betas, unrealized P/L %, "
        "AI per-name risk summaries, sentiment scores, rule-based actions). "
        "Write exactly two paragraphs of markdown (no top-level heading). "
        "Paragraph 1: systemic and concentration risks. "
        "Paragraph 2: practical hedging and risk limits. "
        "Be specific to the data given."
    )

    try:
        text = await _groq_chat(
            system=system_msg,
            user=f"Portfolio snapshot JSON:\n{prompt_context}",
            temperature=0.3,
            max_tokens=1024,
        )
        return text, prompt_context
    except Exception as exc:  # noqa: BLE001
        logger.warning("Groq generate_portfolio_risk_report failed: %s", exc)
        return "", prompt_context
