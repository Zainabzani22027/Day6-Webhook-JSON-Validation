DAY 6 — WEBHOOK PAYLOAD VALIDATION

Quick start (Windows):
  py validate_payloads.py

Quick start (other systems):
  python validate_payloads.py

The script reads the five local JSON examples from payloads/.
It validates required fields, data types, guest-count range, and a real
YYYY-MM-DD date that is not in the past.

Expected result with the supplied examples:
  Processed: 5
  Accepted: 3
  Rejected: 2

Open docs/explanation_note.txt for the plain-words explanation and
diagram/workflow_diagram.png for the labeled workflow diagram.

Everything is fictional and local. Nothing is sent anywhere.
