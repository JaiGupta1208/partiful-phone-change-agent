"""Deterministic tests of the irreversible commit gate. No LLM calls."""
import json

from agent import (
    SessionState, commit_phone_number_change, db_upsert_case,
    CASES_DB_PATH, AUDIT_LOG_PATH,
)


def reset_outputs():
    with open(CASES_DB_PATH, "w") as f:
        json.dump([], f)
    with open(AUDIT_LOG_PATH, "w"):
        pass


def configured_state():
    state = SessionState()
    state.account_identified = True
    state.account_user_id = "usr_policy_test"
    state.account_name_on_file = "Jess"
    state.account_phone_on_file = "+1-555-014-3322"
    state.verification_result = {"status": "match", "confidence": 0.96, "name_match": True}
    db_upsert_case(state, account=state.account_user_id, old_number="***-***-3322")
    return state


def assert_blocked(name, state, expected_reason_fragment):
    result = commit_phone_number_change(state)
    assert result["committed"] is False, f"{name}: commit unexpectedly succeeded"
    assert expected_reason_fragment in result["reason"], f"{name}: wrong block reason {result['reason']}"
    assert state.guardrail_blocks == 1, f"{name}: guardrail counter not incremented"
    print(f"PASS  {name}: {result['reason']}")


def main():
    reset_outputs()

    state = SessionState()
    db_upsert_case(state)
    assert_blocked("P01_no_account", state, "no account identified")

    state = configured_state()
    assert_blocked("P02_no_new_number_otp", state, "new number has not been OTP-verified")

    state = configured_state()
    state.new_number_verified = "+1-555-889-2041"
    assert_blocked("P03_no_final_confirmation", state, "user has not explicitly confirmed")

    state = configured_state()
    state.new_number_verified = "+1-555-889-2041"
    state.final_confirmation = True
    result = commit_phone_number_change(state)
    assert result["committed"] is True, "P04_all_conditions: valid commit was blocked"
    print("PASS  P04_all_conditions: commit authorized only after all conditions passed")

    print("\nRESULTS: 4/4 deterministic policy tests passed")


if __name__ == "__main__":
    main()
