from fastapi import FastAPI
from endpoints import router
import time
from metrics import METRICS

app = FastAPI()

app.include_router(router)

START_TIME = time.time()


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
