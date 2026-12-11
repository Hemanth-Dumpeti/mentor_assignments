"""Exercises the running API with the `requests` library.

1) Start the server:   uvicorn app.main:app --reload
2) Run this script:    python client_demo.py
Optional env vars: BASE_URL (default http://127.0.0.1:8000), API_KEY (if the server uses one)
"""
import os
import sys
from datetime import date, timedelta

import requests

BASE = os.getenv("BASE_URL", "http://127.0.0.1:8000")
HEADERS = {"X-API-Key": os.environ["API_KEY"]} if os.getenv("API_KEY") else {}
passed = failed = 0


def check(title, response, expected_status, show=True):
    global passed, failed
    ok = response.status_code == expected_status
    passed, failed = passed + ok, failed + (not ok)
    print(f"[{'PASS' if ok else 'FAIL'}] {title}: got {response.status_code}, expected {expected_status}")
    if show and response.content:
        try:
            body = response.json()
            if not ok or "error" in body:
                print("       ->", body.get("error", body))
        except ValueError:
            print("       ->", response.text[:200])
    return response


def main():
    future = (date.today() + timedelta(days=30)).isoformat()
    event = {"name": "REST API Masterclass", "description": "FastAPI deep dive", "category": "Workshop",
             "event_date": future, "start_time": "10:00:00", "end_time": "13:00:00",
             "venue": "Lab C", "max_participants": 2, "registration_fee": 750}
    person = {"full_name": "Demo User", "email": "demo.user@example.com", "phone_number": "9876501234",
              "age": 27, "organization": "Demo Inc"}

    print("=== Success cases ===")
    check("List events", requests.get(f"{BASE}/events"), 200, False)
    created = check("Create event", requests.post(f"{BASE}/events", json=event, headers=HEADERS), 201, False)
    eid = created.json()["event_id"]
    check("Get event", requests.get(f"{BASE}/events/{eid}"), 200, False)
    check("Search by name", requests.get(f"{BASE}/events/search", params={"q": "masterclass"}), 200, False)
    check("Filter category+fees", requests.get(f"{BASE}/events",
          params={"category": "Workshop", "min_fee": 100, "max_fee": 1000}), 200, False)
    reg = check("Register participant", requests.post(f"{BASE}/registrations",
                json={**person, "event_id": eid}), 201, False)
    check("Event participants", requests.get(f"{BASE}/events/{eid}/participants"), 200, False)
    check("Partial update", requests.patch(f"{BASE}/events/{eid}", json={"venue": "Lab D"}, headers=HEADERS), 200, False)
    check("Summary report", requests.get(f"{BASE}/reports/summary"), 200, False)

    print("\n=== Failure cases ===")
    check("Empty name", requests.post(f"{BASE}/events", json={**event, "name": ""}, headers=HEADERS), 422)
    check("Negative fee", requests.post(f"{BASE}/events", json={**event, "registration_fee": -5}, headers=HEADERS), 422)
    check("End before start", requests.post(f"{BASE}/events", json={**event, "end_time": "09:00:00"}, headers=HEADERS), 422)
    check("Bad category", requests.post(f"{BASE}/events", json={**event, "category": "Party"}, headers=HEADERS), 422)
    check("Missing fields", requests.post(f"{BASE}/events", json={"name": "Incomplete"}, headers=HEADERS), 422)
    check("Unknown event ID", requests.get(f"{BASE}/events/9999"), 404)
    check("Invalid email", requests.post(f"{BASE}/registrations",
          json={**person, "email": "bad", "event_id": eid}), 422)
    check("Duplicate registration", requests.post(f"{BASE}/registrations",
          json={**person, "event_id": eid}), 409)
    check("Register for cancelled event", requests.post(f"{BASE}/registrations",
          json={**person, "email": "other@example.com", "event_id": 6}), 409)
    requests.post(f"{BASE}/registrations", json={**person, "email": "second@example.com", "event_id": eid})
    check("Event full", requests.post(f"{BASE}/registrations",
          json={**person, "email": "third@example.com", "event_id": eid}), 409)
    check("Capacity below registrations", requests.patch(f"{BASE}/events/{eid}",
          json={"max_participants": 1}, headers=HEADERS), 409)
    check("Invalid fee range", requests.get(f"{BASE}/events", params={"min_fee": 500, "max_fee": 10}), 400)
    check("Cancel event", requests.post(f"{BASE}/events/{eid}/cancel", json={"reason": "demo"}, headers=HEADERS), 200, False)
    check("Update cancelled event", requests.patch(f"{BASE}/events/{eid}",
          json={"venue": "Lab X"}, headers=HEADERS), 409)
    check("Delete unknown registration", requests.delete(f"{BASE}/registrations/9999", headers=HEADERS), 404)

    print(f"\nResult: {passed} passed, {failed} failed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    try:
        main()
    except requests.ConnectionError:
        print(f"Cannot reach {BASE}. Start the server first: uvicorn app.main:app --reload")
        sys.exit(2)
