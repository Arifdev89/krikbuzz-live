#!/usr/bin/env python
"""Black-box check of every endpoint in the API contract against a running server.

    python scripts/smoke_test.py http://127.0.0.1:8000 [admin_email admin_password]
"""
import sys
import time
import uuid

import requests

base = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://127.0.0.1:8000"
failures = 0


def check(label, response, expected):
    global failures
    ok = response.status_code in (expected if isinstance(expected, tuple) else (expected,))
    failures += not ok
    print(f"{'PASS' if ok else 'FAIL'}  {response.status_code}  {label}")
    if not ok:
        print("      ", response.text[:300])
    return response


email = f"smoke-{uuid.uuid4().hex[:8]}@example.com"
creds = {"email": email, "password": "SecurePassword123"}
check("GET /api/health", requests.get(f"{base}/api/health"), 200)
check("POST /api/auth/signup", requests.post(f"{base}/api/auth/signup", json={**creds, "name": "Smoke Fan"}), 201)
token = check("POST /api/auth/login", requests.post(f"{base}/api/auth/login", json=creds), 200).json()["token"]
auth = {"Authorization": f"Bearer {token}"}
check("GET /api/matches", requests.get(f"{base}/api/matches"), 200)
match = f"{base}/api/matches/demo"
board = check("GET scoreboard", requests.get(f"{match}/scoreboard"), 200).json()
since = board["seq"]
time.sleep(7)
balls = check("GET balls?since", requests.get(f"{match}/balls?since={since}"), 200).json()["balls"]
print(f"      {len(balls)} new balls in 7s (simulator {'running' if len(balls) >= 2 else 'NOT running'})")
failures += len(balls) < 2
target = check("GET predictions", requests.get(f"{match}/predictions", headers=auth), 200).json()["open"][0]
body = {**target, "bucket": "6-10"}
first = requests.post(f"{match}/predictions", json=body, headers=auth)
if first.status_code == 409 and "Too late" in first.text:  # the over began between the two calls
    target = requests.get(f"{match}/predictions", headers=auth).json()["open"][0]
    body = {**target, "bucket": "6-10"}
    first = requests.post(f"{match}/predictions", json=body, headers=auth)
check("POST predictions", first, 201)
check("POST duplicate prediction", requests.post(f"{match}/predictions", json=body, headers=auth), 409)
check("GET leaderboard", requests.get(f"{match}/leaderboard"), 200)
check("POST chat", requests.post(f"{match}/chat", json={"text": "Great shot!"}, headers=auth), 201)
check("POST abusive chat", requests.post(f"{match}/chat", json={"text": "you are an idiot"}, headers=auth), 422)
codes = [requests.post(f"{match}/chat", json={"text": f"go team {i}"}, headers=auth) for i in range(4)]
check("chat rate limit (6th message)", codes[-1], 429)
answer = check("POST ask", requests.post(f"{match}/ask", json={"question": "Who is bowling?"}, headers=auth), 200)
print("      ", answer.json()["answer"])
check("POST simulate without token", requests.post(f"{match}/simulate"), 401)
check("POST simulate as fan", requests.post(f"{match}/simulate", headers=auth), 403)
if len(sys.argv) > 3:
    login = requests.post(f"{base}/api/auth/login", json={"email": sys.argv[2], "password": sys.argv[3]}).json()
    admin = {"Authorization": f"Bearer {login['token']}"}
    check("POST simulate as admin", requests.post(f"{match}/simulate", headers=admin), 201)
    check("GET admin overview", requests.get(f"{base}/api/admin/overview", headers=admin), 200)
print("ALL PASSED" if not failures else f"{failures} FAILURE(S)")
sys.exit(1 if failures else 0)
