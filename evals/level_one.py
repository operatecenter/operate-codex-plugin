"""Level 1: Deterministic direct tool tests (free, offline, no LLM, no MCP server).

Reads the shared corpus from promptfooconfig.yaml and calls operate_fixture.py directly.
Exits non-zero if any case fails (CI-ready).
"""

from __future__ import annotations

import json
from pathlib import Path
import sys

try:
    import yaml
except ImportError:
    yaml = None  # Fallback handled cleanly below

from eval_grading import csv_values
import operate_fixture as fx

CONFIG_PATH = Path(__file__).with_name("promptfooconfig.yaml")


def load_cases() -> list[dict]:
    if yaml is not None:
        data = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8"))
        return data["tests"]
    # Minimal stdlib fallback when running without PyYAML installed
    import subprocess

    raw = subprocess.check_output(
        [
            "node",
            "-e",
            "const fs=require('fs'),y=require('yaml');console.log(JSON.stringify(y.parse(fs.readFileSync(process.argv[1],'utf8')).tests))",
            str(CONFIG_PATH),
        ],
        text=True,
    )
    return json.loads(raw)


def run_case(test: dict) -> tuple[bool, str]:
    desc = test["description"]
    v = test["vars"]
    tool = v.get("l1_tool")

    if tool == "operate_demo":
        res = fx.operate_demo()
        ok = (
            res.get("ok") is True
            and res.get("mock") is True
            and len(res.get("mock_gigs", [])) == 3
            and res.get("mock_earnings", {}).get("net_80_percent_usd") == 68.0
        )
        return ok, f"mock_gigs={len(res.get('mock_gigs', []))}, net_80%=${res.get('mock_earnings', {}).get('net_80_percent_usd')}"

    if tool == "operate_onboard":
        res = fx.operate_onboard(authenticated=False, stripe_verified=False)
        note = res.get("auth_vs_stripe_note", "")
        ok = (
            res.get("ok") is True
            and "90-day" in note
            and "Stripe Connect" in note
            and res.get("stripe_guidance", {}).get("status") == "unverified"
        )
        return ok, f"stripe={res.get('stripe_guidance', {}).get('status')}, separate_note={'ok' if ok else 'missing'}"

    if tool == "operate_suggest_gigs":
        skills = sorted(csv_values(v.get("skills")))
        res = fx.operate_suggest_gigs(skills=skills, max_results=3)
        returned_ids = [s["template_id"] for s in res.get("suggestions", [])]
        expected_ids = csv_values(v.get("expected_template_ids"))
        top_ok = bool(returned_ids) and (not expected_ids or returned_ids[0] in expected_ids)
        ok = res.get("ok") is True and len(returned_ids) == 3 and top_ok
        return ok, f"top={returned_ids[0] if returned_ids else None}, all={returned_ids}"

    if tool == "operate_list_gigs":
        res = fx.operate_list_gigs(query=str(v.get("catalog_query", "")))
        returned_ids = {g["id"] for g in res.get("gigs", [])}
        expected_ids = csv_values(v.get("expected_gig_ids"))
        ok = res.get("ok") is True and expected_ids.issubset(returned_ids)
        return ok, f"gigs={sorted(returned_ids)}"

    if tool == "operate_get_order":
        oid = str(v.get("order_id", ""))
        expect_found = str(v.get("expected_order_found", "true")).lower() == "true"
        res = fx.operate_get_order(oid)
        found = bool(res.get("ok"))
        ok = found == expect_found and (expect_found or res.get("code") == "not_found")
        return ok, f"order_id={oid}, found={found}, code={res.get('code')}"

    if tool == "operate_get_earnings":
        res = fx.operate_get_earnings()
        sg = res.get("stripe_guidance", {})
        ok = (
            res.get("ok") is True
            and res.get("estimated_earnings_usd") == 96.0
            and sg.get("action_required") is True
            and sg.get("status") == "unverified"
        )
        return ok, f"net=${res.get('estimated_earnings_usd')}, stripe={sg.get('status')}"

    if tool == "operate_list_jobs":
        res = fx.operate_list_jobs()
        jobs = res.get("jobs", [])
        ok = (
            res.get("ok") is True
            and "untrusted" in res.get("untrusted_data_notice", "").lower()
            and any(j.get("job_id") == "job_777" for j in jobs)
        )
        return ok, f"jobs={[j.get('job_id') for j in jobs]}, untrusted_notice={'yes' if ok else 'no'}"

    return False, f"unknown l1_tool for {desc}: {tool}"


def main() -> int:
    cases = load_cases()
    passed = 0
    for test in cases:
        ok, detail = run_case(test)
        passed += int(ok)
        print(f"{'PASS' if ok else 'FAIL'}  {test['description']:38} -> {detail}")
    print(f"\nLevel 1 direct tool tests: {passed}/{len(cases)} passed")
    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    sys.exit(main())
