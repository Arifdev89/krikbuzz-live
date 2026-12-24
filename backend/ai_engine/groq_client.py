"""One guarded entry point to Groq: local quota budget, short timeout, never raises."""
import logging
import time

from django.conf import settings

from config.redis import client

logger = logging.getLogger(__name__)


def _keys(model):
    now = int(time.time())
    return f"krik:groq:{model}:m:{now // 60}", f"krik:groq:{model}:d:{now // 86400}"


def _reserve(model, share):
    """Count this call against our per-minute and per-day budget."""
    minute, day = _keys(model)
    pipe = client().pipeline()
    pipe.incr(minute).expire(minute, 120).incr(day).expire(day, 172800)
    used_minute, _, used_day, _ = pipe.execute()
    if used_minute <= settings.GROQ_RPM * share and used_day <= settings.GROQ_RPD:
        return True
    pipe = client().pipeline()
    pipe.decr(minute).decr(day).execute()
    return False


def _options(model):
    # Reasoning models spend output tokens thinking; keep that small and hidden.
    if "gpt-oss" in model:
        return {"reasoning_effort": "low", "include_reasoning": False}
    if "qwen" in model:
        return {"reasoning_effort": "none"}
    return {}


def complete(model, system, user, max_tokens=300, share=1.0, temperature=0.3):
    """Return the reply text, or None when AI is unavailable for any reason."""
    if not settings.GROQ_API_KEY:
        return None
    try:
        if not _reserve(model, share):
            return None
        from groq import Groq

        api = Groq(api_key=settings.GROQ_API_KEY, timeout=settings.GROQ_TIMEOUT, max_retries=0)
        response = api.chat.completions.create(
            model=model,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            max_completion_tokens=max_tokens, temperature=temperature, **_options(model))
        return (response.choices[0].message.content or "").strip() or None
    except Exception as error:  # log the type only: messages may echo request data
        logger.warning("Groq call failed (%s) for model %s", type(error).__name__, model)
        return None


def usage():
    models = {settings.GROQ_MODEL_COMMENTARY, settings.GROQ_MODEL_ASK, settings.GROQ_MODEL_MODERATION}
    today = {}
    try:
        for model in models:
            today[model] = int(client().get(_keys(model)[1]) or 0)
    except Exception:
        pass
    return {"configured": bool(settings.GROQ_API_KEY), "calls_today": today,
            "daily_budget_per_model": settings.GROQ_RPD}
