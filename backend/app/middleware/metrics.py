# backend/app/middleware/metrics.py

import time

REQUEST_COUNT = 0
TOTAL_LATENCY = 0


def record_metrics(duration_ms):
    global REQUEST_COUNT, TOTAL_LATENCY

    REQUEST_COUNT += 1
    TOTAL_LATENCY += duration_ms


def get_metrics():
    avg_latency = (
        TOTAL_LATENCY / REQUEST_COUNT if REQUEST_COUNT else 0
    )

    return {
        "requests": REQUEST_COUNT,
        "avg_latency_ms": round(avg_latency, 2)
    }