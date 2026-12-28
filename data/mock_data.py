from datetime import date, timedelta

TOMORROW = (date.today() + timedelta(days=1)).isoformat()

TIME_SLOTS = ["09:00-11:00", "11:00-13:00", "14:00-16:00", "16:00-18:00"]

TECHNICIANS = [
    {"id": 1, "name": "Ravi Sharma", "skills": ["AC", "Refrigerator", "Washing Machine"]},
    {"id": 2, "name": "Amit Verma", "skills": ["Washing Machine", "Microwave", "Geyser"]},
    {"id": 3, "name": "Suresh Patel", "skills": ["AC", "Microwave", "RO Purifier"]},
]

VISITS = [
    {"visit_id": 1, "customer": "Priya Nair", "phone": "+919000000001", "appliance": "AC", "slot": "09:00-11:00", "landmark": "Near City Mall"},
    {"visit_id": 2, "customer": "Rohan Gupta", "phone": "+919000000002", "appliance": "Washing Machine", "slot": "09:00-11:00", "landmark": "Opposite Axis Bank"},
    {"visit_id": 3, "customer": "Ananya Joshi", "phone": "+919000000003", "appliance": "Refrigerator", "slot": "11:00-13:00", "landmark": "Tower B, Green Park"},
    {"visit_id": 4, "customer": "Vikram Singh", "phone": "+919000000004", "appliance": "Microwave", "slot": "11:00-13:00", "landmark": "Behind Metro Station"},
    {"visit_id": 5, "customer": "Neha Kapoor", "phone": "+919000000005", "appliance": "AC", "slot": "14:00-16:00", "landmark": "Next to Apollo Pharmacy"},
    {"visit_id": 6, "customer": "Karan Mehta", "phone": "+919000000006", "appliance": "Geyser", "slot": "14:00-16:00", "landmark": "Sector 14 Gate 2"},
    {"visit_id": 7, "customer": "Meera Iyer", "phone": "+919000000007", "appliance": "RO Purifier", "slot": "16:00-18:00", "landmark": "Shivaji Chowk"},
    {"visit_id": 8, "customer": "Arjun Das", "phone": "+919000000008", "appliance": "Washing Machine", "slot": "16:00-18:00", "landmark": "Near Hanuman Mandir"},
    {"visit_id": 9, "customer": "Pooja Rao", "phone": "+919000000009", "appliance": "AC", "slot": "09:00-11:00", "landmark": "Palm Residency"},
    {"visit_id": 10, "customer": "Siddharth Jain", "phone": "+919000000010", "appliance": "Microwave", "slot": "14:00-16:00", "landmark": "Above SBI ATM"},
]

WAITLIST = [
    {"waitlist_id": 1, "customer": "Kavita Desai", "phone": "+919000000101", "appliance": "AC", "preferred_slot": "09:00-11:00", "priority": 1, "landmark": "Lakeview Apts"},
    {"waitlist_id": 2, "customer": "Manish Tiwari", "phone": "+919000000102", "appliance": "Washing Machine", "preferred_slot": "11:00-13:00", "priority": 2, "landmark": "Station Road"},
    {"waitlist_id": 3, "customer": "Divya Kulkarni", "phone": "+919000000103", "appliance": "Refrigerator", "preferred_slot": "14:00-16:00", "priority": 3, "landmark": "Civil Lines"},
    {"waitlist_id": 4, "customer": "Nikhil Bansal", "phone": "+919000000104", "appliance": "Microwave", "preferred_slot": "16:00-18:00", "priority": 4, "landmark": "Ring Road Square"},
]