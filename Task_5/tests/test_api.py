"""Automated tests (pytest). Run with:  pytest -v"""
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.db import SessionLocal
from app.db_models import Event, Participant
from app.main import app

client = TestClient(app)


def future(days=30):
    return (date.today() + timedelta(days=days)).isoformat()


def new_event(**over):
    body = {"name": "Test Workshop", "description": "demo", "category": "Workshop",
            "event_date": future(), "start_time": "10:00:00", "end_time": "12:00:00",
            "venue": "Room 1", "max_participants": 10, "registration_fee": 99.5}
    body.update(over)
    return body


def person(event_id=1, **over):
    body = {"full_name": "Test User", "email": "test.user@example.com", "phone_number": "9876543210",
            "age": 25, "organization": "ACME", "event_id": event_id}
    body.update(over)
    return body


# ----------------------------------------------------------------------- events
def test_sample_events_exist():
    r = client.get("/events")
    assert r.status_code == 200 and r.json()["total"] >= 5


def test_create_event_success():
    r = client.post("/events", json=new_event())
    assert r.status_code == 201
    data = r.json()
    assert data["event_id"] == 7 and data["status"] == "Upcoming" and data["available_seats"] == 10
    assert r.headers["location"] == "/events/7"


@pytest.mark.parametrize("override", [
    {"name": ""}, {"name": "ab"}, {"name": "x" * 101}, {"name": "!!!"},
    {"registration_fee": -1}, {"max_participants": 0},
    {"end_time": "09:00:00"}, {"end_time": "10:00:00"},
    {"event_date": "2030-13-45"}, {"event_date": "1990-01-01"},
    {"category": "Party"}, {"status": "Maybe"},
    {"event_date": "2000-01-01"},  # Upcoming event in the past
])
def test_create_event_validation_errors(override):
    r = client.post("/events", json=new_event(**override))
    assert r.status_code == 422
    body = r.json()
    assert body["success"] is False and body["error"]["code"] == "VALIDATION_ERROR"


def test_create_event_missing_fields_and_bad_json():
    r = client.post("/events", json={"name": "Only a name"})
    assert r.status_code == 422 and len(r.json()["error"]["details"]) >= 5
    r = client.post("/events", content="{not json", headers={"Content-Type": "application/json"})
    assert r.status_code == 422


def test_get_event_and_not_found():
    assert client.get("/events/1").status_code == 200
    r = client.get("/events/999")
    assert r.status_code == 404 and r.json()["error"]["code"] == "EVENT_NOT_FOUND"
    assert client.get("/events/abc").status_code == 422


def test_filters_and_search():
    assert all(e["category"] == "Workshop" for e in client.get("/events?category=Workshop").json()["events"])
    assert all(e["status"] == "Cancelled" for e in client.get("/events?status=Cancelled").json()["events"])
    fees = [e["registration_fee"] for e in client.get("/events?min_fee=100&max_fee=300").json()["events"]]
    assert fees and all(100 <= f <= 300 for f in fees)
    d = client.get("/events/3").json()["event_date"]
    assert all(e["event_date"] == d for e in client.get(f"/events?date={d}").json()["events"])
    assert client.get("/events/search?q=python").json()["total"] == 1
    assert client.get("/events/search?q=seminar").json()["total"] >= 1  # by category


def test_invalid_query_parameters():
    assert client.get("/events?category=Party").status_code == 422
    assert client.get("/events?date=not-a-date").status_code == 422
    assert client.get("/events?min_fee=-5").status_code == 422
    r = client.get("/events?min_fee=500&max_fee=100")
    assert r.status_code == 400 and r.json()["error"]["code"] == "INVALID_QUERY_PARAMETERS"
    assert client.get("/events?colour=red").status_code == 400
    assert client.get("/events/search").status_code == 422


# ---------------------------------------------------------------- registrations
def test_register_success_and_listed():
    r = client.post("/registrations", json=person())
    assert r.status_code == 201
    assert r.json()["participant_id"] == 10 and r.json()["event_id"] == 1
    listing = client.get("/events/1/participants").json()
    assert listing["total_registered"] == 4


def test_register_duplicate():
    assert client.post("/registrations", json=person()).status_code == 201
    r = client.post("/registrations", json=person(email="TEST.USER@example.com"))
    assert r.status_code == 409 and r.json()["error"]["code"] == "DUPLICATE_REGISTRATION"


def test_register_full_cancelled_completed_unknown():
    r = client.post("/registrations", json=person(event_id=5))
    assert r.status_code == 409 and r.json()["error"]["code"] == "EVENT_CAPACITY_REACHED"
    r = client.post("/registrations", json=person(event_id=6))
    assert r.status_code == 409 and r.json()["error"]["code"] == "EVENT_CANCELLED"
    assert client.post("/registrations", json=person(event_id=4)).status_code == 409
    assert client.post("/registrations", json=person(event_id=999)).status_code == 404


@pytest.mark.parametrize("override", [
    {"email": "not-an-email"}, {"full_name": "A"}, {"full_name": "R2D2 !!"},
    {"phone_number": "123"}, {"phone_number": "abcdefghij"}, {"age": 3}, {"age": 150},
])
def test_register_validation_errors(override):
    assert client.post("/registrations", json=person(**override)).status_code == 422


def test_register_missing_fields():
    assert client.post("/registrations", json={"full_name": "Someone"}).status_code == 422


def test_delete_registration():
    assert client.delete("/registrations/1").status_code == 204
    assert client.delete("/registrations/1").status_code == 404
    assert client.get("/registrations/1").status_code == 404


# ---------------------------------------------------------------------- updates
def test_partial_update_and_status_change():
    r = client.patch("/events/1", json={"venue": "Lab Z", "registration_fee": 0})
    assert r.status_code == 200 and r.json()["venue"] == "Lab Z" and r.json()["name"].startswith("Python")
    r = client.patch("/events/1", json={"status": "Ongoing"})
    assert r.status_code == 200 and r.json()["status"] == "Ongoing"


@pytest.mark.parametrize("body", [
    {}, {"name": ""}, {"max_participants": 0}, {"registration_fee": -3},
    {"end_time": "09:00:00"},          # event 1 starts at 10:00 -> merged check
    {"category": "Party"}, {"unknown_field": 1}, {"name": None},
])
def test_update_validation_errors(body):
    assert client.patch("/events/1", json=body).status_code == 422


def test_update_capacity_below_registrations():
    r = client.patch("/events/1", json={"max_participants": 2})  # 3 registered
    assert r.status_code == 409 and r.json()["error"]["code"] == "CAPACITY_BELOW_REGISTRATIONS"
    assert client.patch("/events/1", json={"max_participants": 3}).status_code == 200


def test_update_cancelled_and_unknown_event():
    r = client.patch("/events/6", json={"venue": "Anywhere"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "CANCELLED_EVENT_UPDATE"
    assert client.patch("/events/999", json={"venue": "Anywhere"}).status_code == 404


def test_cancel_event():
    r = client.post("/events/1/cancel", json={"reason": "Speaker unavailable"})
    assert r.status_code == 200 and r.json()["status"] == "Cancelled"
    assert r.json()["cancellation_reason"] == "Speaker unavailable"
    assert client.post("/events/1/cancel").status_code == 409   # already cancelled
    assert client.post("/events/4/cancel").status_code == 409   # completed
    assert client.post("/events/999/cancel").status_code == 404


# ----------------------------------------------------------------------- report
def test_summary_report():
    r = client.get("/reports/summary")
    assert r.status_code == 200
    d = r.json()
    assert d["total_events"] == 6
    assert d["events_by_status"] == {"upcoming": 3, "ongoing": 1, "completed": 1, "cancelled": 1}
    assert d["total_registered_participants"] == 9
    assert [e["event_id"] for e in d["events_at_full_capacity"]] == [5]
    # 3*499 + 2*250 + 2*150 + 2*1500
    assert d["total_registration_revenue"] == 3*499 + 2*250 + 2*150 + 2*1500


def test_unknown_route_has_structured_error():
    r = client.get("/nope")
    assert r.status_code == 404 and r.json()["success"] is False


# --------------------------------------------------------------------- database
def test_data_is_persisted_in_database():
    event_id = client.post("/events", json=new_event(name="Persisted Event")).json()["event_id"]
    with SessionLocal() as db:  # a brand-new session sees the committed row
        assert db.get(Event, event_id).name == "Persisted Event"


def test_unique_constraint_blocks_duplicate_rows():
    with SessionLocal() as db:
        db.add(Participant(event_id=1, full_name="Dup", email="asha@example.com",
                           phone_number="9999999999", age=30))
        with pytest.raises(IntegrityError):
            db.commit()


def test_registered_count_matches_database_rows():
    client.post("/registrations", json=person(event_id=2))
    with SessionLocal() as db:
        rows = db.scalars(select(Participant).where(Participant.event_id == 2)).all()
    assert client.get("/events/2").json()["registered_count"] == len(rows) == 1


def test_health_checks_database():
    assert client.get("/health").json() == {"status": "ok", "database": "connected"}
