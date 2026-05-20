"""Gemini-backed risk and sentiment helpers (optional; safe fallbacks when disabled)."""

from __future__ import annotations

import asyncio
import json
import logging
import random
import re
from typing import Any, Dict, List, Tuple

from app.config import settings

logger = logging.getLogger(__name__)

_CONFIGURED_KEY: str | None = None
# Gemini 1.5 Flash context is very large; this guards pathological payloads when scaling.
_MAX_PROMPT_CHARS = 950_000


def _relaxed_safety_settings() -> List[Dict[str, Any]]:
    from google.generativeai.types import HarmBlockThreshold, HarmCategory

    return [
        {"category": cat, "threshold": HarmBlockThreshold.BLOCK_NONE}
        for cat in (
            HarmCategory.HARM_CATEGORY_HARASSMENT,
            HarmCategory.HARM_CATEGORY_HATE_SPEECH,
            HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT,
            HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT,
        )
    ]


def _ensure_genai_configured() -> bool:
    global _CONFIGURED_KEY
    key = (settings.gemini_api_key or "").strip()
    if not key:
        return False
    import google.generativeai as genai

    if _CONFIGURED_KEY != key:
        genai.configure(api_key=key)
        _CONFIGURED_KEY = key
    return True


def _strip_json_fence(text: str) -> str:
    t = text.strip()
    m = re.match(r"^```(?:json)?\s*([\s\S]*?)\s*```$", t, re.IGNORECASE)
    if m:
        return m.group(1).strip()
    return t


def _response_text(response: Any) -> str:
    try:
        return (response.text or "").strip()
    except (ValueError, AttributeError):
        return ""


def _serialize_portfolio(portfolio_data: Dict[str, Any]) -> str:
    """Serialize portfolio for the prompt; compact or trim only if unusually large."""
    data = dict(portfolio_data)
    holdings = data.get("holdings")
    if isinstance(holdings, list) and len(holdings) > 2000:
        logger.warning("Trimming holdings list from %s to 2000 rows for Gemini prompt size.", len(holdings))
        data["holdings"] = holdings[:2000]
        data["holdings_trimmed"] = True
    payload_json = json.dumps(data, indent=2, default=str)
    if len(payload_json) > _MAX_PROMPT_CHARS:
        payload_json = json.dumps(data, default=str)
    if len(payload_json) > _MAX_PROMPT_CHARS:
        logger.warning("Portfolio JSON still exceeds max prompt size; hard-truncating.")
        payload_json = payload_json[: _MAX_PROMPT_CHARS - 50] + "\n... (truncated) ..."
    return payload_json


async def _generate_with_retry(model: Any, contents: Any) -> Any:
    """Run sync ``generate_content`` in a thread; retry on rate limits and transient errors."""
    from google.api_core.exceptions import InternalServerError, ResourceExhausted, ServiceUnavailable, TooManyRequests

    max_attempts = 4
    base_delay = 4.0  # ~15 RPM free tier: space requests when bursty

    for attempt in range(max_attempts):
        try:

            def _call() -> Any:
                return model.generate_content(contents)

            return await asyncio.to_thread(_call)
        except (ResourceExhausted, TooManyRequests) as exc:
            if attempt == max_attempts - 1:
                logger.warning(
                    "Gemini quota/rate limit after %s attempts (free tier ~15 RPM). %s",
                    max_attempts,
                    exc,
                )
                raise
            delay = base_delay * (2**attempt) + random.uniform(0, 1.5)
            logger.info(
                "Gemini rate limited; sleeping %.1fs before retry %s/%s",
                delay,
                attempt + 2,
                max_attempts,
            )
            await asyncio.sleep(delay)
        except (ServiceUnavailable, InternalServerError) as exc:
            if attempt == max_attempts - 1:
                logger.warning("Gemini unavailable after retries: %s", exc)
                raise
            delay = 2.0 * (2**attempt) + random.uniform(0, 0.5)
            await asyncio.sleep(delay)
    raise RuntimeError("unreachable")  # pragma: no cover


async def analyze_ticker_risk(ticker: str, headlines: List[str]) -> Tuple[str, float]:
    """
    Evaluate recent headlines for a single ticker.

    Returns ``(risk_summary, sentiment_score)`` with safe defaults on any failure.
    ``sentiment_score`` is in ``[-1.0, 1.0]``.
    """
    if not _ensure_genai_configured():
        return "", 0.0
    if not headlines:
        return "", 0.0

    import google.generativeai as genai

    system_instruction = (
        "You are a concise equity risk analyst. Given news headlines for one ticker, "
        "respond with a JSON object only, keys: "
        '"risk_summary" (one short sentence, max ~200 chars), '
        '"sentiment_score" (number from -1.0 very negative to 1.0 very positive, 0 neutral). '
        "No markdown, no prose outside JSON."
    )
    model = genai.GenerativeModel(
        settings.gemini_model_name,
        system_instruction=system_instruction,
        safety_settings=_relaxed_safety_settings(),
        generation_config=genai.GenerationConfig(
            temperature=0.2,
            response_mime_type="application/json",
        ),
    )

    try:
        hl_text = "\n".join(f"- {h}" for h in headlines[:10])
        resp = await _generate_with_retry(model, f"Ticker: {ticker}\nHeadlines:\n{hl_text}")
        raw = _response_text(resp)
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
        logger.warning("Gemini analyze_ticker_risk failed for %s: %s", ticker, exc)
        return "", 0.0


async def generate_portfolio_risk_report(portfolio_data: Dict[str, Any]) -> str:
    """
    Produce a two-paragraph markdown brief as Chief Risk Officer.

    On failure or missing API key, returns an empty string.
    """
    if not _ensure_genai_configured():
        return ""

    import google.generativeai as genai

    system_instruction = (
        "You are the Chief Risk Officer for a retail equity portfolio. "
        "You will receive JSON with holdings (sectors, betas, unrealized P/L %, "
        "AI per-name risk summaries, sentiment scores, rule-based actions). "
        "Write exactly two paragraphs of markdown (no top-level heading). "
        "Paragraph 1: systemic and concentration risks, sector/factor concentration, "
        "beta exposure vs market. Paragraph 2: practical hedging and risk limits "
        "(diversification, position sizing, index/options hedges at a high level—no trade tickets). "
        "Be specific to the data given; if a field is null, acknowledge uncertainty briefly."
    )
    model = genai.GenerativeModel(
        settings.gemini_model_name,
        system_instruction=system_instruction,
        safety_settings=_relaxed_safety_settings(),
        generation_config=genai.GenerationConfig(temperature=0.3),
    )

    try:
        payload_json = _serialize_portfolio(portfolio_data)
        resp = await _generate_with_retry(
            model,
            f"Portfolio snapshot JSON:\n{payload_json}",
        )
        text = _response_text(resp)
        return text
    except Exception as exc:  # noqa: BLE001
        logger.warning("Gemini generate_portfolio_risk_report failed: %s", exc)
        return ""
