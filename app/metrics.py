"""Prometheus instrumentation, scoped to one application per process."""
from time import perf_counter

from fastapi import FastAPI, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest


REQUESTS = Counter("ringkasbencana_http_requests_total", "HTTP requests", ["service", "status"])
LATENCY = Histogram(
    "ringkasbencana_http_request_duration_seconds", "End-to-end summarize latency",
    ["service"], buckets=(0.1, 0.25, 0.5, 1, 2, 3, 5, 7.5, 10, 15, 20, 30, 60),
)


def install_metrics(app: FastAPI, service: str):
    # Publish a zero-valued series before the first request so rate() has a baseline.
    LATENCY.labels(service)
    REQUESTS.labels(service, "200")
    REQUESTS.labels(service, "422")

    @app.middleware("http")
    async def measure(request: Request, call_next):
        if request.url.path != "/summarize":
            return await call_next(request)
        started = perf_counter()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            return response
        finally:
            REQUESTS.labels(service, str(status)).inc()
            LATENCY.labels(service).observe(perf_counter() - started)

    @app.get("/metrics", include_in_schema=False)
    def metrics():
        return Response(generate_latest(), headers={"Content-Type": CONTENT_TYPE_LATEST})
