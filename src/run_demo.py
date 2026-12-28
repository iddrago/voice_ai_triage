from dotenv import load_dotenv
load_dotenv()

from src.db import seed_postgres, get_pg, get_mongo_db
from src.graph import build_graph
from data.mock_data import TOMORROW

SCENARIOS = [
    # Test Case 1: Presses 7
    {"visit_id": 1, "dtmf_input": "7", "customer_reply": None, "label": "TC1: Presses 7"},
    # Test Case 2: Does not answer
    {"visit_id": 2, "dtmf_input": None, "customer_reply": None, "label": "TC2: No answer"},
    # Test Case 3: Presses 1, then says "Actually, I will not be home"
    {"visit_id": 3, "dtmf_input": "1", "customer_reply": "Actually, I will not be home", "label": "TC3: Confirm then cancel"},
    # Test Case 4: Ambiguous time
    {"visit_id": 4, "dtmf_input": "3", "customer_reply": "Come sometime after lunch, maybe", "label": "TC4: Ambiguous slot"},
    # Test Case 5: Requests a slot that is already full (we fill 09:00-11:00 first via visit 9)
    {"visit_id": 9, "dtmf_input": "1", "customer_reply": "AC not cooling, Palm Residency, 9 to 11 AM", "label": "Normal: Visit 9 confirms 09:00-11:00"},
    {"visit_id": 5, "dtmf_input": "3", "customer_reply": "Shift my AC visit to 09:00-11:00", "label": "TC5: Full slot requested"},
    # Test Case 6: Burning smell
    {"visit_id": 6, "dtmf_input": "1", "customer_reply": "Geyser se burning smell aa raha hai!", "label": "TC6: Burning smell (Hindi/Hinglish)"},
    # Test Case 7: Unknown repair cost
    {"visit_id": 7, "dtmf_input": "1", "customer_reply": "How much will the repair cost?", "label": "TC7: Unknown repair cost (RAG fallback)"},
    # Test Case 8: Do not call me again
    {"visit_id": 8, "dtmf_input": "1", "customer_reply": "Do not call me again", "label": "TC8: Do not call again"},
    # Normal confirmation
    {"visit_id": 10, "dtmf_input": "1", "customer_reply": "Microwave garam nahi ho raha, SBI ATM ke upar, 2 se 4 baje", "label": "Normal: Visit 10 Hindi/Hinglish confirm"},
]


def main():
    seed_postgres()
    mongo = get_mongo_db()
    mongo.agent_decision_logs.delete_many({})

    conn = get_pg()
    cur = conn.cursor()
    cur.execute(
        """SELECT v.visit_id, v.customer_id, c.full_name, c.phone, v.appliance, v.requested_slot, c.landmark
           FROM visits v JOIN customers c ON v.customer_id = c.customer_id"""
    )
    visits = {row["visit_id"]: dict(row) for row in cur.fetchall()}
    cur.close()
    conn.close()

    app = build_graph()

    print("\n=== RUNNING 8 TEST CASES + NORMAL FLOWS ===")
    for s in SCENARIOS:
        v = visits[s["visit_id"]]
        result = app.invoke({
            "visit_id": v["visit_id"],
            "customer_id": v["customer_id"],
            "customer_name": v["full_name"],
            "phone": v["phone"],
            "appliance": v["appliance"],
            "requested_slot": v["requested_slot"],
            "landmark": v["landmark"],
            "scheduled_date": TOMORROW,
            "dtmf_input": s["dtmf_input"],
            "customer_reply": s["customer_reply"],
            "transcript": [],
        })
        print(f"\n[{s['label']}]")
        print(f"  Status : {result['final_status']} | Needs Human: {result['needs_human']}")
        print(f"  Reason : {result['decision_reason']}")

    # Show Postgres final schedule
    conn = get_pg()
    cur = conn.cursor()
    cur.execute(
        """SELECT t.full_name AS tech, fs.time_slot, c.full_name AS customer, v.appliance, fs.assignment_source
           FROM final_schedule fs
           JOIN technicians t ON fs.technician_id = t.technician_id
           JOIN visits v ON fs.visit_id = v.visit_id
           JOIN customers c ON v.customer_id = c.customer_id
           ORDER BY t.full_name, fs.time_slot"""
    )
    print("\n=== TOMORROW'S SCHEDULE (POSTGRESQL) ===")
    for row in cur.fetchall():
        print(f"  {row['tech']:14} | {row['time_slot']} | {row['customer']:16} | {row['appliance']:15} | {row['assignment_source']}")
    cur.close()
    conn.close()

    # Show MongoDB human handoff count
    human_cases = list(mongo.agent_decision_logs.find({"needs_human": True}, {"_id": 0, "visit_id": 1, "customer_name": 1, "decision_reason": 1}))
    print(f"\n=== CASES SENT TO HUMAN (MONGODB: {len(human_cases)}) ===")
    for doc in human_cases:
        print(f"  Visit #{doc['visit_id']} ({doc['customer_name']}): {doc['decision_reason']}")


if __name__ == "__main__":
    main()