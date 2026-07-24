from __future__ import annotations

import json
import logging
import time
import uuid
from collections import Counter
from threading import Lock

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger("educore.request")
_REQUESTS = Counter()
_ERRORS = Counter()
_TOTAL_DURATION = 0.0
_LOCK = Lock()


class RequestContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        global _TOTAL_DURATION
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id
        started = time.perf_counter()
        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        finally:
            elapsed = time.perf_counter() - started
            with _LOCK:
                _REQUESTS[(request.method, request.url.path, status_code)] += 1
                if status_code >= 500:
                    _ERRORS[request.url.path] += 1
                _TOTAL_DURATION += elapsed
            payload = {
                "event": "http_request",
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status": status_code,
                "duration_ms": round(elapsed * 1000, 2),
            }
            logger.info(json.dumps(payload, ensure_ascii=False))
            if 'response' in locals():
                response.headers["X-Request-ID"] = request_id
                response.headers["X-Process-Time-Ms"] = str(round(elapsed * 1000, 2))


def prometheus_metrics() -> str:
    lines = [
        "# HELP educore_http_requests_total Total de solicitudes HTTP.",
        "# TYPE educore_http_requests_total counter",
    ]
    with _LOCK:
        for (method, path, status), value in sorted(_REQUESTS.items()):
            safe_path = path.replace('"', '\\"')
            lines.append(f'educore_http_requests_total{{method="{method}",path="{safe_path}",status="{status}"}} {value}')
        lines.extend([
            "# HELP educore_http_errors_total Total de errores HTTP 5xx.",
            "# TYPE educore_http_errors_total counter",
        ])
        for path, value in sorted(_ERRORS.items()):
            safe_path = path.replace('"', '\\"')
            lines.append(f'educore_http_errors_total{{path="{safe_path}"}} {value}')
        lines.extend([
            "# HELP educore_http_request_duration_seconds_sum Duración acumulada de solicitudes.",
            "# TYPE educore_http_request_duration_seconds_sum counter",
            f"educore_http_request_duration_seconds_sum {_TOTAL_DURATION}",
        ])
    return "\n".join(lines) + "\n"
