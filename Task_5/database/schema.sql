-- Reference schema generated from app/db_models.py (MySQL dialect).
-- The API creates these tables automatically (AUTO_CREATE_TABLES=true).

CREATE TABLE events (
	event_id INTEGER NOT NULL AUTO_INCREMENT, 
	name VARCHAR(100) NOT NULL, 
	description VARCHAR(1000) NOT NULL, 
	category VARCHAR(20) NOT NULL, 
	event_date DATE NOT NULL, 
	start_time TIME NOT NULL, 
	end_time TIME NOT NULL, 
	venue VARCHAR(150) NOT NULL, 
	max_participants INTEGER NOT NULL, 
	registration_fee NUMERIC(10, 2) NOT NULL, 
	status VARCHAR(20) NOT NULL, 
	cancellation_reason VARCHAR(255), 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (event_id), 
	CONSTRAINT ck_events_capacity_positive CHECK (max_participants > 0), 
	CONSTRAINT ck_events_fee_non_negative CHECK (registration_fee >= 0), 
	CONSTRAINT ck_events_end_after_start CHECK (end_time > start_time)
);

CREATE INDEX ix_events_name ON events (name);
CREATE INDEX ix_events_event_date ON events (event_date);
CREATE INDEX ix_events_status ON events (status);
CREATE INDEX ix_events_category ON events (category);

CREATE TABLE participants (
	participant_id INTEGER NOT NULL AUTO_INCREMENT, 
	full_name VARCHAR(100) NOT NULL, 
	email VARCHAR(255) NOT NULL, 
	phone_number VARCHAR(20) NOT NULL, 
	age INTEGER NOT NULL, 
	organization VARCHAR(100), 
	event_id INTEGER NOT NULL, 
	registration_date DATETIME NOT NULL, 
	PRIMARY KEY (participant_id), 
	CONSTRAINT uq_participant_event_email UNIQUE (event_id, email), 
	CONSTRAINT ck_participants_age_positive CHECK (age > 0), 
	FOREIGN KEY(event_id) REFERENCES events (event_id) ON DELETE CASCADE
);

CREATE INDEX ix_participants_event_id ON participants (event_id);
