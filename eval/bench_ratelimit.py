"""Measure ASGI request latency with the SQLite token bucket enabled and bypassed."""
from __future__ import annotations
import asyncio
import json
import logging
import os
import platform
import time
from pathlib import Path
import httpx
from backend.app.db import initialize_database
from backend.app.main import app

logging.getLogger("httpx").setLevel(logging.WARNING)

async def run_case(enabled: bool, requests: int, concurrency: int):
    os.environ["RATE_LIMIT_ENABLED"]="true" if enabled else "false"
    os.environ["RATE_LIMIT_CAPACITY"]=str(requests+10)
    os.environ["RATE_LIMIT_REFILL_PER_SECOND"]=str(requests+10)
    initialize_database()
    semaphore=asyncio.Semaphore(concurrency)
    latencies=[]
    statuses={}
    transport=httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport,base_url="http://loanlens") as client:
        async def one():
            async with semaphore:
                started=time.perf_counter()
                response=await client.get("/api/v1/applications",headers={"X-API-Key":os.getenv("API_KEY","synthetic-demo-key-change-me")})
                latencies.append((time.perf_counter()-started)*1000)
                statuses[response.status_code]=statuses.get(response.status_code,0)+1
        started=time.perf_counter()
        await asyncio.gather(*(one() for _ in range(requests)))
        elapsed=time.perf_counter()-started
    latencies.sort()
    percentile=lambda p: round(latencies[min(len(latencies)-1,int((len(latencies)-1)*p))],3)
    return {"limiter_enabled":enabled,"requests":requests,"concurrency":concurrency,"seconds":round(elapsed,3),"throughput_rps":round(requests/elapsed,2),"p50_ms":percentile(.50),"p95_ms":percentile(.95),"p99_ms":percentile(.99),"status_counts":statuses}

async def main():
    results={"machine":{"platform":platform.platform(),"python":platform.python_version()},"cases":[await run_case(False,500,40),await run_case(True,500,40)],"note":"In-process ASGI benchmark; SQLite token bucket and local process only, not a production multi-host Redis benchmark."}
    Path("eval/results").mkdir(parents=True,exist_ok=True)
    Path("eval/results/ratelimit.json").write_text(json.dumps(results,indent=2))
    print(json.dumps(results,indent=2))

if __name__=="__main__":
    asyncio.run(main())
