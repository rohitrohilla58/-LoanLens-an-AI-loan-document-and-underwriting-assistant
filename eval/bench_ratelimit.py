"""Measure in-process illustrative scoring latency, not Redis throughput."""
import asyncio, statistics, time
from backend.app.services.risk import score_risk
async def main():
    samples=[]
    for _ in range(1000):
        start=time.perf_counter(); score_risk({"back_dti":.4,"ltv":.8,"credit_score":700}); samples.append((time.perf_counter()-start)*1000)
    samples.sort(); print({"iterations":len(samples),"p50_ms":statistics.median(samples),"p95_ms":samples[int(.95*len(samples))-1],"p99_ms":samples[int(.99*len(samples))-1],"scope":"in-process scoring only; not HTTP or Redis rate limiting"})
if __name__ == "__main__": asyncio.run(main())
