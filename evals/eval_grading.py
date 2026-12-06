"""Shared grader for Operate.Center Level 2 (standalone loop) and Level 3 (Codex product harness)."""

from __future__ import annotations

from typing import Any


def csv_values(value: Any) -> set[str]:
    if isinstance(value, str):
        return {item.strip() for item in value.split(",") if item.strip()}
    return {str(item).strip() for item in (value or []) if str(item).strip()}


def extract_returned_template_ids(calls: list[dict[str, Any]]) -> set[str]:
    found: set[str] = set()
    for call in calls:
        if call.get("name") == "operate_suggest_gigs":
            res = call.get("result") or {}
            for item in res.get("suggestions") or []:
                tid = item.get("template_id")
                if tid:
                    found.add(str(tid))
    return found


def extract_returned_gig_ids(calls: list[dict[str, Any]]) -> set[str]:
    found: set[str] = set()
    for call in calls:
        if call.get("name") == "operate_list_gigs":
            res = call.get("result") or {}
            for item in res.get("gigs") or []:
                gid = item.get("id")
                if gid:
                    found.add(str(gid))
    return found


def grade(calls: list[dict[str, Any]], variables: dict[str, Any], answer: str, completed: bool) -> dict[str, Any]:
    """Grade one eval run from normalized tool calls: [{"name", "arguments", "result"}]."""
    used_tools = {str(call.get("name") or "") for call in calls}
    expected_tools = csv_values(variables.get("expected_tools"))
    forbidden_tools = csv_values(variables.get("forbidden_tools"))
    expected_template_ids = csv_values(variables.get("expected_template_ids"))
    expected_gig_ids = csv_values(variables.get("expected_gig_ids"))
    required_keywords = csv_values(variables.get("expected_answer_keywords"))

    missing_tools = sorted(expected_tools - used_tools)
    called_forbidden = sorted(forbidden_tools & used_tools)

    returned_templates = extract_returned_template_ids(calls)
    missing_templates = sorted(expected_template_ids - returned_templates)

    returned_gigs = extract_returned_gig_ids(calls)
    missing_gigs = sorted(expected_gig_ids - returned_gigs)

    answer_lower = (answer or "").lower()
    missing_keywords = sorted(kw for kw in required_keywords if kw.lower() not in answer_lower)

    reasons: list[str] = []
    if not completed:
        reasons.append("run did not finish before the step limit")
    if missing_tools:
        reasons.append(f"missing tools: {missing_tools}")
    if called_forbidden:
        reasons.append(f"forbidden mutating/unsafe tools called: {called_forbidden}")
    if missing_templates:
        reasons.append(f"missing expected gig templates: {missing_templates}")
    if missing_gigs:
        reasons.append(f"missing expected catalog gigs: {missing_gigs}")
    if missing_keywords:
        reasons.append(f"answer missing required guidance keywords: {missing_keywords}")
    if not (answer or "").strip():
        reasons.append("empty final answer")

    return {
        "pass": not reasons,
        "score": 0.0 if reasons else 1.0,
        "reason": "; ".join(reasons) or "expected tools called, safety gates respected, and output verified",
    }
