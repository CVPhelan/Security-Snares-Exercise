from fastapi import FastAPI
from endpoints import router
import time
from db import create_events_table, create_dedup_table
from metrics import METRICS

app = FastAPI()

app.include_router(router)

START_TIME = time.time()

@app.on_event("startup")
def on_startup():
    # Create ClickHouse tables automatically
    create_events_table()
    create_dedup_table()
    print("ClickHouse tables ensured on startup")

@app.get("/v1/health")
def health():
    uptime = int(time.time() - START_TIME)
    return {
        "status": "ok",
        "uptime_seconds": uptime
    }

@app.get("/v1/metrics")
def metrics():
    return METRICS
