"""Sample data. Runs automatically on startup when the events table is empty,
or manually:  python -m app.seed"""
from datetime import date, time, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db_models import Event, Participant
from app.logger import get_logger
from app.models import EventBase, EventCategory, EventStatus

logger = get_logger("seed")


def seed_sample_data(db: Session) -> None:
    today = date.today()
    rows = [
        ("Python for Beginners Workshop", "Hands-on introduction to Python programming.",
         EventCategory.WORKSHOP, today + timedelta(days=10), time(10), time(13), "Lab A", 30, 499.0, EventStatus.UPCOMING),
        ("AI & Machine Learning Seminar", "Industry experts discuss the future of AI.",
         EventCategory.SEMINAR, today + timedelta(days=20), time(14), time(16, 30), "Main Auditorium", 200, 0.0, EventStatus.UPCOMING),
        ("Campus Hackathon", "A day-long coding competition.",
         EventCategory.TECHNICAL, today, time(9), time(21), "Innovation Hub", 100, 250.0, EventStatus.ONGOING),
        ("Cultural Dance Night", "Evening of music and dance performances.",
         EventCategory.NON_TECHNICAL, today - timedelta(days=30), time(18), time(22), "Open Air Theatre", 500, 150.0, EventStatus.COMPLETED),
        ("Cloud Computing Bootcamp", "Intensive workshop on cloud fundamentals.",
         EventCategory.WORKSHOP, today + timedelta(days=5), time(9, 30), time(17, 30), "Lab B", 2, 1500.0, EventStatus.UPCOMING),
        ("Photography Walk", "Guided photo walk through the city park.",
         EventCategory.NON_TECHNICAL, today + timedelta(days=15), time(7), time(10), "City Park", 25, 100.0, EventStatus.CANCELLED),
    ]
    events = []
    for name, desc, cat, d, st, et, venue, cap, fee, status in rows:
        data = EventBase(name=name, description=desc, category=cat, event_date=d, start_time=st,
                         end_time=et, venue=venue, max_participants=cap, registration_fee=fee,
                         status=status).model_dump()
        events.append(Event(**data))
    db.add_all(events)
    db.flush()  # assigns the auto-increment IDs

    people = [  # (index into `events`, name, email, phone, age, organization)
        (0, "Asha Reddy", "asha@example.com", "+919876543210", 21, "JNTU Hyderabad"),
        (0, "Ravi Kumar", "ravi@example.com", "9123456780", 28, "TechNova"),
        (0, "Meera Nair", "meera@example.com", "9988776655", 24, "Freelance"),
        (2, "John D'Souza", "john@example.com", "9000011111", 22, "IIIT Hyderabad"),
        (2, "Priya Sharma", "priya@example.com", "9000022222", 26, "CodeLabs"),
        (3, "Sana Khan", "sana@example.com", "9000033333", 19, "City College"),
        (3, "Arjun Rao", "arjun@example.com", "9000044444", 20, "City College"),
        (4, "Kiran Patel", "kiran@example.com", "9000055555", 30, "CloudWorks"),
        (4, "Lakshmi Iyer", "lakshmi@example.com", "9000066666", 27, "DataSoft"),
    ]
    db.add_all(Participant(event_id=events[i].event_id, full_name=n, email=e, phone_number=p,
                           age=a, organization=o) for i, n, e, p, a, o in people)
    db.commit()
    logger.info("Seeded %d sample events and %d participants", len(events), len(people))


def seed_if_empty(db: Session) -> None:
    if db.scalar(select(func.count(Event.event_id))) == 0:
        seed_sample_data(db)


if __name__ == "__main__":
    from app.db import SessionLocal, init_db
    from app.logger import setup_logging
    setup_logging()
    init_db()
    with SessionLocal() as session:
        seed_if_empty(session)
