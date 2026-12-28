-- Tomorrow's schedule grouped/ordered by technician
SELECT
    t.full_name AS technician,
    fs.time_slot,
    c.full_name AS customer,
    v.appliance,
    v.issue_summary,
    c.landmark,
    fs.assignment_source,
    fs.decision_reason
FROM final_schedule fs
JOIN technicians t ON fs.technician_id = t.technician_id
JOIN visits v ON fs.visit_id = v.visit_id
JOIN customers c ON v.customer_id = c.customer_id
WHERE fs.scheduled_date = CURRENT_DATE + INTERVAL '1 day'
ORDER BY t.full_name, fs.time_slot;