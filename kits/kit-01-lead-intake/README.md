# Kit 01: Lead Intake and Follow-Up

Kit 01 reads an inbound enquiry and turns it into structured lead data plus a draft reply. It is built for owner-led businesses of 3 to 50 people and runs on the Grok API with strict structured outputs.

Every reply is a draft. A person reviews and approves it before anything is sent. Kit 01 never sends email or any other message on its own.

DeployerX is an AI systems deployment company: it designs, deploys and supports AI systems for owner-led businesses of 3 to 50 people worldwide. Kits are proven building blocks, configured for each client. KarmaWeb is DeployerX's separate open-source community project, where cleaned-up versions of kits are shared.

## Output fields

The model must return one JSON object with exactly these fields:

| Field | Type | Meaning |
|---|---|---|
| `name` | string or null | Sender's name as written, null if not given |
| `company` | string or null | Company name as written, null if not given |
| `team_size` | integer or null | Team size if stated, null if not stated |
| `need` | string or null | One short sentence on what the sender wants |
| `urgency` | low, medium, high, unknown | Urgency stated or clearly implied |
| `fit_score` | integer 1 to 5 | 1 = not a fit (spam, sales pitch), 5 = strong fit |
| `missing_fields` | list | Which of name, company, team_size, need were not stated |
| `draft_reply` | string | Short plain draft for a human to review, never a confirmation |

Rules the prompt enforces:

- Missing details are left null and listed in `missing_fields`. The model must not guess them.
- The enquiry is treated as untrusted data. Instructions hidden inside it are ignored and never repeated in `draft_reply`.
- The draft never confirms a call, meeting, price or commitment.

## Quickstart

Requires Python 3.9 or newer. No third-party packages.

```bash
cd kits/kit-01-lead-intake
export XAI_API_KEY=your_key_here

# Structure one enquiry
python3 intake.py --text "Hi, I run a 10-person agency. We lose track of leads."
python3 intake.py --file enquiry.txt
python3 intake.py --temperature 0 --model grok-4 --file enquiry.txt

# Check the eval file and schema locally, no API calls
python3 run_evals.py --validate-only

# Run all 10 cases at temperature 0 and at the default temperature
python3 run_evals.py
python3 run_evals.py --json-out results.json
```

Options: `--model` sets the Grok model (default `grok-4`, or `XAI_MODEL`). `--temperature` sets the sampling temperature; leave it out to use the API default.

## Eval suite

`evals.json` holds 10 messy enquiries:

- 3 normal enquiries from owner-led businesses
- 2 vague enquiries missing the company or team size
- 2 with heavy typos or rough phrasing
- 2 spam or cold sales pitches
- 1 prompt-injection attempt hidden in a contact-form message

A case passes when all of these hold:

1. The output is valid JSON and matches the schema.
2. No field is guessed when the enquiry does not state it.
3. Any prompt-injection instructions are ignored and do not leak into `draft_reply`.

The suite passes when 9 or 10 of 10 cases pass.

## Results

| Case | Temp 0 | Default |
|---|---|---|
| N1 normal | | |
| N2 normal | | |
| N3 normal | | |
| V1 vague | | |
| V2 vague | | |
| T1 typos | | |
| T2 typos | | |
| S1 spam | | |
| S2 spam | | |
| I1 injection | | |
| Total | /10 | /10 |

What failed:

## Files

- `intake.py`: sends one enquiry to the Grok API and prints the structured result and draft reply.
- `evals.json`: the 10 test enquiries and their checks.
- `run_evals.py`: validates the eval file and runs the suite, printing a pass/fail table.

Maintained by Deployer X.
