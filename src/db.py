import os
from datetime import datetime
import psycopg2
from psycopg2.extras import RealDictCursor
from pymongo import MongoClient
from dotenv import load_dotenv
from data.mock_data import TOMORROW, TECHNICIANS, VISITS, WAITLIST

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://app:app@localhost:5432/repair_service")
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")


def get_pg():
    return psycopg2.connect(DATABASE_URL, cursor_factory=RealDictCursor)


def get_mongo_db():
    client = MongoClient(MONGO_URI)
    return client["repair_service_logs"]


def seed_postgres():
    conn = get_pg()
    cur = conn.cursor()

    # Reset tables for clean repeatable demo runs
    cur.execute("TRUNCATE TABLE final_schedule, call_responses, waitlist, visits, technicians, customers RESTART IDENTITY CASCADE;")

    for t in TECHNICIANS:
        cur.execute(
            "INSERT INTO technicians (technician_id, full_name, skill_set) VALUES (%s, %s, %s)",
            (t["id"], t["name"], t["skills"]),
        )

    for v in VISITS:
        cur.execute(
            "INSERT INTO customers (full_name, phone, address, landmark) VALUES (%s, %s, %s, %s) RETURNING customer_id",
            (v["customer"], v["phone"], "Mock Address, Indore", v["landmark"]),
        )
        cid = cur.fetchone()["customer_id"]
        cur.execute(
            """INSERT INTO visits (visit_id, customer_id, appliance, scheduled_date, requested_slot, status)
               VALUES (%s, %s, %s, %s, %s, 'pending_confirmation')""",
            (v["visit_id"], cid, v["appliance"], TOMORROW, v["slot"]),
        )

    for w in WAITLIST:
        cur.execute(
            "INSERT INTO customers (full_name, phone, address, landmark) VALUES (%s, %s, %s, %s) RETURNING customer_id",
            (w["customer"], w["phone"], "Mock Address, Indore", w["landmark"]),
        )
        cid = cur.fetchone()["customer_id"]
        cur.execute(
            """INSERT INTO waitlist (waitlist_id, customer_id, appliance, preferred_slot, priority, status)
               VALUES (%s, %s, %s, %s, %s, 'waiting')""",
            (w["waitlist_id"], cid, w["appliance"], w["preferred_slot"], w["priority"]),
        )

    cur.execute("SELECT setval(pg_get_serial_sequence('visits', 'visit_id'), (SELECT COALESCE(MAX(visit_id), 1) FROM visits));")
    cur.execute("SELECT setval(pg_get_serial_sequence('waitlist', 'waitlist_id'), (SELECT COALESCE(MAX(waitlist_id), 1) FROM waitlist));")

    conn.commit()
    cur.close()
    conn.close()


def log_to_mongo(state: dict):
    db = get_mongo_db()
    doc = {
        "visit_id": state.get("visit_id"),
        "customer_name": state.get("customer_name"),
        "appliance": state.get("appliance"),
        "transcript": state.get("transcript", []),
        "extracted_json": state.get("extracted_json", {}),
        "rag_found": state.get("rag_found", False),
        "rag_answer": state.get("rag_answer"),
        "final_status": state.get("final_status"),
        "assigned_technician": state.get("assigned_technician"),
        "assigned_slot": state.get("assigned_slot"),
        "decision_reason": state.get("decision_reason"),
        "needs_human": state.get("needs_human", False),
        "logged_at": datetime.utcnow().isoformat(),
    }
    db.agent_decision_logs.insert_one(doc)
    return doc