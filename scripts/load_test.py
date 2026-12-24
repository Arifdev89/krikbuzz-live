#!/usr/bin/env python
"""Connect N WebSocket clients and measure delivery latency and completeness.

    python scripts/load_test.py --clients 50 --seconds 60
    python scripts/load_test.py --url ws://127.0.0.1:8000/ws --url ws://127.0.0.1:8001/ws

Latency = client receive time - ball.created_at, so run it on the same host as
the server (or with synchronised clocks).
"""
import argparse
import asyncio
import json
import statistics
import sys
import time
from datetime import datetime

import websockets


async def client(url, deadline, record):
    async with websockets.connect(url, open_timeout=20) as ws:
        record["connected"] = True
        while (left := deadline - time.time()) > 0:
            try:
                message = json.loads(await asyncio.wait_for(ws.recv(), left))
            except asyncio.TimeoutError:
                break
            if message["type"] == "ball":
                created = datetime.fromisoformat(message["ball"]["created_at"].replace("Z", "+00:00"))
                record["seqs"].append(message["seq"])
                record["latency"].append(time.time() - created.timestamp())


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", action="append", help="repeat to spread clients over instances")
    parser.add_argument("--match", default="demo")
    parser.add_argument("--clients", type=int, default=50)
    parser.add_argument("--seconds", type=int, default=60)
    args = parser.parse_args()
    urls = args.url or ["ws://127.0.0.1:8000/ws"]
    deadline = time.time() + args.seconds
    records = [{"connected": False, "seqs": [], "latency": []} for _ in range(args.clients)]
    outcomes = await asyncio.gather(
        *[client(f"{urls[i % len(urls)]}?matchId={args.match}", deadline, r) for i, r in enumerate(records)],
        return_exceptions=True)

    errors = [o for o in outcomes if isinstance(o, BaseException)]
    latency = sorted(x for r in records for x in r["latency"])
    if not latency:
        sys.exit(f"No balls received. Errors: {errors[:3]}")
    # Every client must hold one unbroken run of seqs; edges differ only by connect/close timing.
    first = max(r["seqs"][0] for r in records if r["seqs"])
    last = min(r["seqs"][-1] for r in records if r["seqs"])
    expected = set(range(first, last + 1))
    missing = sum(len(expected - set(r["seqs"])) for r in records)
    disordered = sum(r["seqs"] != list(range(r["seqs"][0], r["seqs"][-1] + 1)) for r in records if r["seqs"])
    connected = sum(r["connected"] for r in records)
    worst = latency[-1]
    print(f"clients connected : {connected}/{args.clients} over {len(urls)} instance(s)")
    print(f"balls in window   : {len(expected)} (seq {first}-{last})")
    print(f"deliveries        : {len(latency)}")
    print(f"missing           : {missing}")
    print(f"clients with gaps, duplicates or reordering: {disordered}")
    print(f"latency ms        : median {statistics.median(latency) * 1000:.0f}, "
          f"p95 {latency[int(len(latency) * .95)] * 1000:.0f}, p99 {latency[int(len(latency) * .99)] * 1000:.0f}, "
          f"max {worst * 1000:.0f}")
    ok = connected == args.clients and not errors and not missing and not disordered and worst < 1
    print("RESULT            :", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    asyncio.run(main())
