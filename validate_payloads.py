"""
Local mock webhook payload validator.
Reads JSON files from payloads/ and writes accepted/rejected results.
No accounts, API keys, network calls, or live services are used.
"""
import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INPUT_DIR = ROOT / "payloads"
ACCEPTED_DIR = ROOT / "accepted"
REJECTED_DIR = ROOT / "rejected"

REQUIRED_FIELDS = ["booking_id", "name", "phone", "service", "preferred_date", "guests"]
TEXT_FIELDS = ["booking_id", "name", "phone", "service"]
MAX_GUESTS = 20

def validate(payload):
    reasons = []
    if not isinstance(payload, dict):
        return ["Payload must be a JSON object."]

    for field in REQUIRED_FIELDS:
        if field not in payload:
            reasons.append(f"Missing required field: {field}")

    for field in TEXT_FIELDS:
        if field in payload and (not isinstance(payload[field], str) or not payload[field].strip()):
            reasons.append(f"Field '{field}' must be a non-empty string.")

    if "guests" in payload:
        # bool is a subclass of int in Python, so exclude it explicitly.
        if isinstance(payload["guests"], bool) or not isinstance(payload["guests"], int):
            reasons.append("Field 'guests' must be an integer.")
        elif not 1 <= payload["guests"] <= MAX_GUESTS:
            reasons.append(f"Field 'guests' must be between 1 and {MAX_GUESTS}.")

    if "preferred_date" in payload:
        if not isinstance(payload["preferred_date"], str):
            reasons.append("Field 'preferred_date' must be a string in YYYY-MM-DD format.")
        else:
            try:
                chosen_date = date.fromisoformat(payload["preferred_date"])
                if chosen_date < date.today():
                    reasons.append("Field 'preferred_date' must not be in the past.")
            except ValueError:
                reasons.append("Field 'preferred_date' must be a real date in YYYY-MM-DD format.")

    if "notes" in payload and not isinstance(payload["notes"], str):
        reasons.append("Field 'notes' must be a string when provided.")

    return reasons

def clean_record(payload):
    """Create a predictable record for a later human-reviewed step."""
    return {
        "booking_id": payload["booking_id"].strip(),
        "customer": {
            "name": payload["name"].strip(),
            "phone": payload["phone"].strip()
        },
        "booking": {
            "service": payload["service"].strip(),
            "preferred_date": payload["preferred_date"],
            "guests": payload["guests"],
            "notes": payload.get("notes", "").strip()
        },
        "workflow": {
            "status": "Pending human review",
            "next_step_draft": "Prepare a confirmation message or calendar entry after a person checks the details.",
            "sent": False
        }
    }

def main():
    ACCEPTED_DIR.mkdir(exist_ok=True)
    REJECTED_DIR.mkdir(exist_ok=True)

    # Remove old generated JSON/TXT files so reruns show only current results.
    for folder in (ACCEPTED_DIR, REJECTED_DIR):
        for old_file in folder.iterdir():
            if old_file.is_file() and old_file.suffix in {".json", ".txt"}:
                old_file.unlink()

    files = sorted(INPUT_DIR.glob("*.json"))
    accepted_count = 0
    rejected_count = 0

    for path in files:
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            reasons = validate(payload)
        except json.JSONDecodeError as exc:
            payload = None
            reasons = [f"Invalid JSON syntax: {exc.msg} (line {exc.lineno}, column {exc.colno})."]

        if reasons:
            rejected_count += 1
            (REJECTED_DIR / path.name).write_text(
                json.dumps(payload, indent=2, ensure_ascii=False) if payload is not None
                else path.read_text(encoding="utf-8"),
                encoding="utf-8"
            )
            reason_text = "Rejected payload: " + path.name + "\n\n" + "\n".join(
                f"- {reason}" for reason in reasons
            ) + "\n"
            (REJECTED_DIR / f"{path.stem}_reason.txt").write_text(reason_text, encoding="utf-8")
            print(f"REJECTED {path.name}: {'; '.join(reasons)}")
        else:
            accepted_count += 1
            record = clean_record(payload)
            out_path = ACCEPTED_DIR / f"{path.stem}_summary.json"
            out_path.write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")
            print(f"ACCEPTED {path.name} -> {out_path.name}")

    report = (
        f"Payloads processed: {len(files)}\n"
        f"Accepted: {accepted_count}\n"
        f"Rejected: {rejected_count}\n"
        "Mode: local mock files only; nothing was sent.\n"
    )
    (ROOT / "run_report.txt").write_text(report, encoding="utf-8")
    print("\n" + report)

if __name__ == "__main__":
    main()
