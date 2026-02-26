from fastapi import FastAPI
from app.endpoints import router
import time

app = FastAPI()

app.include_router(router)

START_TIME = time.time()
METRICS = {}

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
