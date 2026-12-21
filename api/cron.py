"""Authenticated Vercel Cron endpoint for the daily bot."""

from __future__ import annotations

import hmac
import json
import logging
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler
from typing import Any

from bot import Settings, run_bot_once

LOGGER = logging.getLogger("x_automation.vercel")


def publishing_is_enabled() -> bool:
    """Fail closed unless all three explicit deployment switches are set."""
    return (
        os.getenv("BOT_ENABLED", "false").strip().lower() == "true"
        and os.getenv("POST_TO_X", "false").strip().lower() == "true"
        and os.getenv("X_AUTOMATION_PUBLISH_APPROVAL", "") == "APPROVED"
    )


class handler(BaseHTTPRequestHandler):
    """Vercel's Python file-based function handler for GET /api/cron."""

    def _respond(self, status: int, payload: dict[str, Any], headers: dict[str, str] | None = None) -> None:
        body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if not publishing_is_enabled():
            self._respond(HTTPStatus.OK, {"ok": True, "skipped": True})
            return

        cron_secret = os.getenv("CRON_SECRET", "")
        authorization = self.headers.get("Authorization", "")
        expected = f"Bearer {cron_secret}" if cron_secret else ""
        if not expected or not hmac.compare_digest(authorization, expected):
            self._respond(HTTPStatus.UNAUTHORIZED, {"ok": False, "error": "unauthorized"})
            return

        try:
            settings = Settings.from_env()
            settings.validate()
            result = run_bot_once(settings)
            self._respond(
                HTTPStatus.OK,
                {"ok": True, "post_success": result.get("post_success", {})},
            )
        except Exception:
            LOGGER.exception("Scheduled bot run failed")
            self._respond(HTTPStatus.INTERNAL_SERVER_ERROR, {"ok": False, "error": "run_failed"})

    def do_POST(self) -> None:
        self._respond(
            HTTPStatus.METHOD_NOT_ALLOWED,
            {"ok": False, "error": "method_not_allowed"},
            headers={"Allow": "GET"},
        )
