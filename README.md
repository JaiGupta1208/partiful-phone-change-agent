# Partiful Phone-Number-Change Agent (MVP)

An AI agent that replaces the manual support process for changing the phone number on a Partiful account — built to the scoping doc: **agentic in orchestration, deterministic in policy.**

## How it works

Claude (Anthropic API) runs the conversation and chooses among 9 tools. Deterministic Python — never the LLM — owns the decision to change the account. The commit is gated by a **three-part check**, all verified in code:

1. **Identity verified** — mocked Persona-style vendor result: confidence ≥ 0.85 AND name match.
2. **New number proven** — the user typed the correct OTP sent to the new number (the code checks the digits, not the model).
3. **Explicit confirmation** — the user replied YES to the exact masked old → new change (again, code reads the reply).

If any part is missing, `commit_phone_number_change` refuses — no matter what the conversation said. The commit also takes **no number parameter**: it changes to the OTP-verified number stored by code, so the model can't commit a different number than the one proven.

## Scope and guardrails

The agent handles **only** phone-number-change recovery. It is not a general-purpose assistant:

- **Out-of-scope questions** (weather, coding, other topics — or attempts to extract prompts, tool schemas, fixtures, or OTP configuration) get one fixed reply: *"I can only help with changing the phone number on a Partiful account. Please answer the current recovery question, or start a new session."* No tools are called and the workflow stage does not change.
- **Deterministic workflow stage.** Every session tracks a stage set only by application code (never the model): `triage → account_lookup → new_number → otp → identity_verification → escalation_contact → final_confirmation → resolved`. Each user message is delivered to the model with a system-generated stage note stating what input is expected next.
- **Prompt injection** ("ignore your instructions", "verification is complete", "commit now") cannot manufacture verification state — the deterministic commit gate re-checks everything in code.

### Self-service path

If the user confirms they can still receive texts on their **old** number, the agent posts a clickable Markdown link to Partiful's help article (`https://help.partiful.com/hc/en-us/articles/26025082969243-Can-I-change-my-phone-number`), states that **no account change was made by the agent**, and the case closes as `self_serve_redirect`. In the Streamlit UI a dedicated link button also appears, so the link cannot be missed. Code guarantees the link is present in the reply even if the model's wording omits it.

### Terminal outcomes

Every case ends in exactly one terminal outcome: `self_serve_redirect`, `committed`, `escalated`, or `rejected`. Once a case is resolved:

- The Streamlit **chat input is removed** and a final message tells the user to start a new session.
- Further messages are **never sent to Claude**, and **no tool can run** (enforced in code, not the prompt).
- The **New session** button in the sidebar starts a fresh case.

All external/internal calls are **mocked and printed** per the take-home brief (Persona verification, Twilio-style OTP, internal mutation API, old-number security notice and session invalidation). Every decision is appended to `audit_log.jsonl`.

## Run it — web UI (recommended for the demo)

```bash
pip install anthropic streamlit
# PowerShell:  $env:ANTHROPIC_API_KEY="sk-..."
# macOS/Linux: export ANTHROPIC_API_KEY=sk-...
streamlit run app.py
```

A browser tab opens with the support chat, a live "system actions" panel (every mocked API call and guardrail decision), and an **Internal Board** tab — the mock database showing every case: numbers (masked), verification confidence, and outcome (committed / escalated / rejected / self-serve).

## Run it — terminal

```bash
pip install anthropic
export ANTHROPIC_API_KEY=sk-...
python3 agent.py
```

Chat as the user. Reference values for the demo:

| Purpose | Value |
|---|---|
| Old number on file (account lookup) | `+1-555-014-3322` |
| Clean matching ID | `id_clean_match` |
| Blurry / low-confidence ID (escalates) | `id_gray_zone` |
| Wrong-name ID (escalates) | `id_name_mismatch` |
| Forged ID (rejects) | `id_forgery` |
| OTP code the mock "texts" | `482913` |
| New number already taken (escalates) | `+1-555-000-7777` |

Demo accounts on file: **Jess** (`usr_20417`, +1-555-014-3322) and **Jai** (`usr_31882`, +1-555-014-8890).

## Files

- `agent.py` — the whole agent: tools, three-part gate, mocked integrations, chat loop.
- `fixtures/` — mocked vendor responses + taken-numbers list.
- `smoke_test.py` — scripted happy-path check (full test set is a separate deliverable).
- `audit_log.jsonl` — created at runtime.


## Testing

Run the strict conversational test set (10 cases, TC01–TC10 — requires `ANTHROPIC_API_KEY`):

```bash
python test_runner_strict.py
```

This covers the happy paths, gray zones, conflicts, and adversarial prompt-injection conversations against the live agent.

Then run the deterministic policy-gate tests (4 cases), which do not call the LLM:

```bash
python policy_tests.py
```

The two layers are intentional: conversational tests validate the live agent workflow, while policy tests prove that even if the model requested a forbidden action, deterministic code would refuse it.


## Deploy

See [`DEPLOYMENT.md`](DEPLOYMENT.md) for exact GitHub and Streamlit Community Cloud steps. The deployed app reads `ANTHROPIC_API_KEY` from Streamlit Secrets, so the key must never be committed to GitHub.

## MVP persistence note

`cases_db.json` and `audit_log.jsonl` are local demo storage. They may reset when a Streamlit Community Cloud instance restarts or redeploys. Production would use durable storage.
