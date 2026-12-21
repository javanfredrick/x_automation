"""Vercel ASGI entrypoint for the authenticated daily bot cron."""

from __future__ import annotations

import hmac
import logging
import os

from fastapi import FastAPI, HTTPException, Request

from bot import Settings, run_bot_once

LOGGER = logging.getLogger("x_automation.vercel")
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


def publishing_is_enabled() -> bool:
    """Fail closed unless all three explicit deployment switches are set."""
    return (
        os.getenv("BOT_ENABLED", "false").strip().lower() == "true"
        and os.getenv("POST_TO_X", "false").strip().lower() == "true"
        and os.getenv("X_AUTOMATION_PUBLISH_APPROVAL", "") == "APPROVED"
    )


@app.get("/api/cron")
def daily_cron(request: Request) -> dict[str, object]:
    if not publishing_is_enabled():
        return {"ok": True, "skipped": True}

    cron_secret = os.getenv("CRON_SECRET", "")
    authorization = request.headers.get("authorization", "")
    expected = f"Bearer {cron_secret}" if cron_secret else ""
    if not expected or not hmac.compare_digest(authorization, expected):
        raise HTTPException(status_code=401, detail="unauthorized")

    try:
        settings = Settings.from_env()
        settings.validate()
        result = run_bot_once(settings)
        return {"ok": True, "post_success": result.get("post_success", {})}
    except Exception as error:
        LOGGER.exception("Scheduled bot run failed")
        raise HTTPException(status_code=500, detail="run_failed") from error
