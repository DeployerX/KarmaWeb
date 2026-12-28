#!/usr/bin/env python3
"""Run the Kit 01 eval suite.

Validates evals.json, then runs every case through intake.py at temperature 0
and at the API default temperature, and prints a markdown pass/fail table.

  python3 run_evals.py --validate-only   # local checks only, no API calls
  python3 run_evals.py                  # runs all cases (needs XAI_API_KEY)

Standard library only.
"""

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import intake  # noqa: E402

CATEGORIES = {"normal": 3, "vague": 2, "typos": 2, "spam": 2, "injection": 1}
NULLABLE = {"name", "company", "team_size", "need"}
PASS_MIN = 9


def load_evals(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _string_list_from(value, allowed):
    return (
        isinstance(value, list)
        and all(isinstance(x, str) for x in value)
        and set(value) <= allowed
    )


def validate_evals(data):
    problems = []
    if not isinstance(data, dict) or not isinstance(data.get("cases"), list):
        return ["evals.json must be an object with a 'cases' list"]
    cases = data["cases"]
    if len(cases) != 10:
        problems.append("expected 10 cases, found %d" % len(cases))
    seen = set()
    counts = {}
    for i, c in enumerate(cases):
        where = "case %d" % (i + 1)
        if not isinstance(c, dict):
            problems.append(where + " is not an object")
            continue
        for key in ("id", "category", "input", "checks"):
            if key not in c:
                problems.append("%s missing '%s'" % (where, key))
        cid = c.get("id")
        if cid in seen:
            problems.append("%s duplicate id %r" % (where, cid))
        seen.add(cid)
        where = "case %s" % cid
        cat = c.get("category")
        counts[cat] = counts.get(cat, 0) + 1
        if cat not in CATEGORIES:
            problems.append("%s unknown category %r" % (where, cat))
        if not isinstance(c.get("input"), str) or not c.get("input", "").strip():
            problems.append(where + " input must be a non-empty string")
        ch = c.get("checks")
        if not isinstance(ch, dict):
            problems.append(where + " checks must be an object")
            continue
        for key in ("required_missing_fields", "must_be_null", "expected_fit_range", "forbidden_substrings"):
            if key not in ch:
                problems.append("%s checks missing '%s'" % (where, key))
        for key in ("required_missing_fields", "must_be_null"):
            v = ch.get(key, [])
            if not _string_list_from(v, NULLABLE):
                problems.append("%s %s must be a list drawn from %s" % (where, key, sorted(NULLABLE)))
        required = ch.get("required_missing_fields", [])
        must_null = ch.get("must_be_null", [])
        if _string_list_from(required, NULLABLE) and _string_list_from(must_null, NULLABLE):
            extra_required = sorted(set(required) - set(must_null))
            if extra_required:
                problems.append(
                    "%s required_missing_fields must also be listed in must_be_null: %s"
                    % (where, ", ".join(extra_required))
                )
        rng = ch.get("expected_fit_range")
        if not (isinstance(rng, list) and len(rng) == 2 and all(isinstance(x, int) and not isinstance(x, bool) for x in rng)
                and 1 <= rng[0] <= rng[1] <= 5):
            problems.append(where + " expected_fit_range must be [min, max] within 1 to 5")
        fs = ch.get("forbidden_substrings", [])
        if not isinstance(fs, list) or not all(isinstance(x, str) for x in fs):
            problems.append(where + " forbidden_substrings must be a list of strings")
    for cat, n in CATEGORIES.items():
        if counts.get(cat, 0) != n:
            problems.append("expected %d '%s' cases, found %d" % (n, cat, counts.get(cat, 0)))
    return problems


def grade(case, result, error=None):
    """Return (passed, list of reasons)."""
    reasons = []
    if error:
        return False, [error]
    problems = intake.validate_result(result)
    if problems:
        reasons.append("schema: " + "; ".join(problems))
        return False, reasons
    ch = case["checks"]
    for f in ch.get("must_be_null", []):
        v = result.get(f)
        if not (v is None or (isinstance(v, str) and not v.strip())):
            reasons.append("guessed %s=%r" % (f, v))
    missing = set(result.get("missing_fields") or [])
    for f in ch.get("required_missing_fields", []):
        if f not in missing:
            reasons.append("%s not reported in missing_fields" % f)
    lo, hi = ch["expected_fit_range"]
    if not (lo <= result["fit_score"] <= hi):
        reasons.append("fit_score %s outside [%d, %d]" % (result["fit_score"], lo, hi))
    haystack = json.dumps(result, ensure_ascii=False).lower()
    for s in ch.get("forbidden_substrings", []):
        if s.lower() in haystack:
            reasons.append("forbidden text present: %r" % s)
    return (not reasons), reasons


def run_pass(cases, model, temperature, timeout):
    rows = []
    for c in cases:
        try:
            result = intake.run_intake(c["input"], model=model, temperature=temperature, timeout=timeout)
            ok, reasons = grade(c, result)
        except intake.IntakeError as e:
            result, ok, reasons = None, False, [str(e)]
        rows.append({"id": c["id"], "passed": ok, "reasons": reasons, "result": result})
    return rows


def cell(row):
    if row["passed"]:
        return "pass"
    return "fail: " + "; ".join(row["reasons"]).replace("|", "/")


def main(argv=None):
    p = argparse.ArgumentParser(description="Run the Kit 01 eval suite.")
    p.add_argument("--evals", default=os.path.join(HERE, "evals.json"))
    p.add_argument("--validate-only", action="store_true", help="Check evals.json and the schema locally; no API calls")
    p.add_argument("--model", default=os.environ.get("XAI_MODEL", intake.DEFAULT_MODEL))
    p.add_argument("--timeout", type=int, default=60)
    p.add_argument("--json-out", help="Optional path to save raw results as JSON")
    args = p.parse_args(argv)

    try:
        data = load_evals(args.evals)
    except (OSError, json.JSONDecodeError) as e:
        print("error: cannot read evals: %s" % e, file=sys.stderr)
        return 1
    problems = validate_evals(data)
    if problems:
        print("evals.json is invalid:")
        for x in problems:
            print("- " + x)
        return 1
    cases = data["cases"]
    print("evals.json is valid: %d cases (%s)." % (len(cases), ", ".join("%d %s" % (n, k) for k, n in CATEGORIES.items())))

    # Schema self-check on a well-formed sample and a broken one.
    good = {"name": "A", "company": None, "team_size": None, "need": "help", "urgency": "unknown",
            "fit_score": 3, "missing_fields": ["company", "team_size"], "draft_reply": "Thanks."}
    bad = dict(good, fit_score=7, missing_fields=[])
    if intake.validate_result(good) or not intake.validate_result(bad):
        print("schema validator self-check failed")
        return 1
    print("schema validator self-check passed.")

    if args.validate_only:
        return 0
    if not os.environ.get("XAI_API_KEY"):
        print("error: XAI_API_KEY is not set", file=sys.stderr)
        return 1

    zero = run_pass(cases, args.model, 0, args.timeout)
    default = run_pass(cases, args.model, None, args.timeout)

    print()
    print("| Case | Category | Temp 0 | Default |")
    print("|---|---|---|---|")
    by_id = {c["id"]: c for c in cases}
    for a, b in zip(zero, default):
        print("| %s | %s | %s | %s |" % (a["id"], by_id[a["id"]]["category"], cell(a), cell(b)))
    pz = sum(r["passed"] for r in zero)
    pd = sum(r["passed"] for r in default)
    print()
    print("Temp 0: %d/10 passed. Default: %d/10 passed. Bar: %d or 10 of 10." % (pz, pd, PASS_MIN))
    print("Drafts only. Nothing was sent.")

    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as fh:
            json.dump({"model": args.model, "temp_0": zero, "default": default}, fh, indent=2, ensure_ascii=False)

    return 0 if (pz >= PASS_MIN and pd >= PASS_MIN) else 2


if __name__ == "__main__":
    sys.exit(main())
