CREATE TABLE customers (
    customer_id SERIAL PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    phone VARCHAR(20) NOT NULL UNIQUE,
    address TEXT NOT NULL,
    landmark TEXT,
    preferred_language VARCHAR(10) DEFAULT 'en',
    do_not_call BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE technicians (
    technician_id SERIAL PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    skill_set TEXT[] NOT NULL,
    active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE visits (
    visit_id SERIAL PRIMARY KEY,
    customer_id INT NOT NULL REFERENCES customers(customer_id),
    appliance VARCHAR(100) NOT NULL,
    issue_summary TEXT,
    scheduled_date DATE NOT NULL,
    requested_slot VARCHAR(20) NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'pending_confirmation',
    -- pending_confirmation, confirmed, cancelled, rescheduled, needs_human, no_answer, dnc_blocked
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE waitlist (
    waitlist_id SERIAL PRIMARY KEY,
    customer_id INT NOT NULL REFERENCES customers(customer_id),
    appliance VARCHAR(100) NOT NULL,
    issue_summary TEXT,
    preferred_slot VARCHAR(20) NOT NULL,
    priority INT NOT NULL DEFAULT 1, -- 1 = highest
    status VARCHAR(20) NOT NULL DEFAULT 'waiting', -- waiting, promoted, declined
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE call_responses (
    response_id SERIAL PRIMARY KEY,
    visit_id INT REFERENCES visits(visit_id),
    customer_id INT NOT NULL REFERENCES customers(customer_id),
    dtmf_input VARCHAR(10),       -- '1', '2', '3', '7', or NULL
    outcome VARCHAR(30) NOT NULL, -- confirmed, cancelled, reschedule_requested, invalid_key, no_answer, dnc
    raw_reply TEXT,
    recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE final_schedule (
    schedule_id SERIAL PRIMARY KEY,
    visit_id INT UNIQUE REFERENCES visits(visit_id),
    technician_id INT NOT NULL REFERENCES technicians(technician_id),
    scheduled_date DATE NOT NULL,
    time_slot VARCHAR(20) NOT NULL,
    assignment_source VARCHAR(30) NOT NULL, -- 'original' or 'waitlist_backfill'
    decision_reason TEXT NOT NULL,
    CONSTRAINT no_double_booking UNIQUE (technician_id, scheduled_date, time_slot)
);