-- Handy queries to run in MySQL Workbench after the API has started.
USE event_manager;

SHOW TABLES;
DESCRIBE events;
DESCRIBE participants;

SELECT * FROM events;
SELECT * FROM participants;

-- Registrations per event (same numbers as GET /reports/summary)
SELECT e.event_id, e.name, e.status, e.max_participants,
       COUNT(p.participant_id) AS registered,
       COUNT(p.participant_id) * e.registration_fee AS revenue
FROM events e
LEFT JOIN participants p ON p.event_id = e.event_id
GROUP BY e.event_id, e.name, e.status, e.max_participants, e.registration_fee
ORDER BY e.event_id;

-- Events that reached maximum capacity
SELECT e.event_id, e.name
FROM events e JOIN participants p ON p.event_id = e.event_id
GROUP BY e.event_id, e.name, e.max_participants
HAVING COUNT(*) >= e.max_participants;
