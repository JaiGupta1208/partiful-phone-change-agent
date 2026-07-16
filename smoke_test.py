"""Single happy-path smoke test; verifies the terminal DB outcome and audit event."""
import json
import os
import sys
import anthropic
from agent import PartifulPhoneChangeAgent, DEMO_OTP_CODE, CASES_DB_PATH, AUDIT_LOG_PATH

client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
agent = PartifulPhoneChangeAgent(client)
turns = [
    "Hi, I need to change my phone number.",
    "No, I cannot receive texts on the old number.",
    "The old number is +1-555-014-3322",
    "The new number is +1-555-889-2041",
    DEMO_OTP_CODE,
    "Here's my ID: id_clean_match",
    "YES",
]
for turn in turns:
    if agent.state.resolved:
        break
    agent.send_user_message(turn)
with open(CASES_DB_PATH) as f:
    row = next(r for r in json.load(f) if r["case_id"] == agent.state.session_id)
events = []
with open(AUDIT_LOG_PATH) as f:
    for line in f:
        if line.strip():
            record = json.loads(line)
            if record.get("session_id") == agent.state.session_id:
                events.append(record.get("event"))
ok = row["status"] == "committed" and "PHONE_NUMBER_CHANGE_COMMITTED" in events
print("HAPPY PATH:", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
