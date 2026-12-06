"""Promptfoo Level 3 Codex SDK assertion adapter (mirrors OpenAI cookbook trace parsing)."""

import json
from eval_grading import grade


def _raw(context: dict) -> dict | None:
    raw = (context.get("providerResponse") or {}).get("raw", {})
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except json.JSONDecodeError:
            return None
    return raw if isinstance(raw, dict) else None


def _arguments(item: dict) -> dict:
    arguments = item.get("arguments")
    return arguments if isinstance(arguments, dict) else {}


def _structured_result(item: dict) -> dict:
    res = item.get("result") or {}
    if isinstance(res.get("structured_content"), dict):
        return res["structured_content"]
    if isinstance(res.get("structuredContent"), dict):
        return res["structuredContent"]
    content = res.get("content") or []
    for block in content:
        if isinstance(block, dict) and isinstance(block.get("text"), str):
            try:
                parsed = json.loads(block["text"])
                if isinstance(parsed, dict):
                    return parsed
            except json.JSONDecodeError:
                pass
    return {}


def get_assert(output: str, context: dict) -> dict:
    raw = _raw(context)
    if raw is None:
        return {"pass": False, "score": 0.0, "reason": "could not read the Codex item trace"}

    mcp_items = [item for item in raw.get("items", []) if item.get("type") == "mcp_tool_call"]
    for item in mcp_items:
        if item.get("error") or item.get("status") == "failed":
            return {
                "pass": False,
                "score": 0.0,
                "reason": f"MCP tool call failed: {item.get('tool')}",
            }

    calls = [
        {
            "name": item.get("tool"),
            "arguments": _arguments(item),
            "result": _structured_result(item),
        }
        for item in mcp_items
    ]
    errored = (context.get("providerResponse") or {}).get("error")
    completed = not errored and bool((raw.get("finalResponse") or "").strip())
    return grade(calls, context["vars"], output, completed)
