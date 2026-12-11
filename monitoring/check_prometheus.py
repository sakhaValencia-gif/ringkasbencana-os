"""Smoke test for the local Prometheus deployment (run after both APIs start)."""
import json
import math
import sys
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

PROM = "http://127.0.0.1:9090"
BACKEND = "http://127.0.0.1:8000"
SERVICES = {"backend", "model-service"}
COUNTER = "ringkasbencana_http_requests_total"
HISTOGRAM = "ringkasbencana_http_request_duration_seconds"


def get_json(url, payload=None, timeout=10):
    data = json.dumps(payload).encode() if payload is not None else None
    req = Request(url, data=data, headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=timeout) as response:
        return json.load(response)


def query(expr, label="service"):
    response = get_json(f"{PROM}/api/v1/query?{urlencode({'query': expr})}")
    if response["status"] != "success":
        raise RuntimeError(response)
    return {row["metric"][label]: float(row["value"][1])
            for row in response["data"]["result"]}


def wait_for(check, description, seconds=35):
    deadline = time.monotonic() + seconds
    while True:
        if check():
            print(f"OK: {description}", flush=True)
            return
        if time.monotonic() >= deadline:
            raise RuntimeError(f"Gagal: {description}")
        time.sleep(2)


def counters(status):
    return query(f'sum by (service) ({COUNTER}{{status="{status}"}})')


def main():
    def targets_up():
        targets = get_json(f"{PROM}/api/v1/targets")["data"]["activeTargets"]
        jobs = {t["labels"]["job"]: t for t in targets}
        for name in sorted(SERVICES):
            t = jobs.get(name, {})
            if t.get("health") != "up":
                print(f"{name}: {t.get('lastError') or 'belum UP'}", flush=True)
        return all(jobs.get(name, {}).get("health") == "up" for name in SERVICES)

    wait_for(targets_up, "backend dan model-service UP")
    wait_for(lambda: SERVICES.issubset(query(f"sum by (service) ({HISTOGRAM}_count)")),
             "baseline histogram tersedia")
    before = counters(200)
    before_error = counters(422).get("backend", 0)
    result = get_json(f"{BACKEND}/summarize", {
        "text": "Banjir melanda wilayah setelah hujan deras. Petugas membantu evakuasi warga terdampak.",
        "mode": "sedang",
    }, timeout=75)
    print(f"OK: inferensi {result['waktu_inferensi_ms']} ms")
    try:
        get_json(f"{BACKEND}/summarize", {"text": "", "mode": "sedang"})
        raise RuntimeError("Request kosong seharusnya ditolak")
    except HTTPError as exc:
        if exc.code != 422:
            raise
    def requests_seen():
        after = counters(200)
        return (all(after.get(s, 0) >= before.get(s, 0) + 1 for s in SERVICES)
                and counters(422).get("backend", 0) >= before_error + 1)
    wait_for(requests_seen, "request sukses dan HTTP 422 tercatat")
    for expr, name in [(f"sum by (service) ({HISTOGRAM}_count)", "histogram latency"),
                       (f"histogram_quantile(0.95, sum by (le,service) (rate({HISTOGRAM}_bucket[1m])))", "latency p95"),
                       (f"histogram_quantile(0.99, sum by (le,service) (rate({HISTOGRAM}_bucket[1m])))", "latency p99")]:
        def present():
            values = query(expr)
            return all(math.isfinite(values.get(s, math.nan)) for s in SERVICES)
        wait_for(present, name)
    for metric in ("process_cpu_seconds_total", "process_resident_memory_bytes"):
        values = query(f'sum by (job) ({metric}{{job=~"backend|model-service"}})', "job")
        if not SERVICES.issubset(values):
            raise RuntimeError(f"Metrik Linux belum lengkap: {metric}")
        print(f"OK: {metric}: {values}")
    print("LULUS: Prometheus menerima metrik kedua API.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, RuntimeError) as exc:
        print(f"GAGAL: {exc}", file=sys.stderr)
        sys.exit(1)
