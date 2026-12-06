"""Read-only live/staging smoke verifier for /api/mcp/openai and OAuth 2.1 discovery endpoints.

Usage:
    python3 smoke_live.py
    OPERATE_BASE_URL=http://127.0.0.1:3000 python3 smoke_live.py
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request

BASE_URL = os.environ.get("OPERATE_BASE_URL", "https://operate.center").rstrip("/")
MCP_URL = f"{BASE_URL}/api/mcp/openai"


def http_json(url: str, payload: dict | None = None, headers: dict | None = None) -> tuple[int, dict, dict]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req_headers = {"Accept": "application/json", "User-Agent": "operate-eval-smoke/1.0"}
    if payload is not None:
        req_headers["Content-Type"] = "application/json"
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, data=data, headers=req_headers, method="POST" if payload is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status, dict(resp.headers), json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(raw)
        except Exception:
            parsed = {"raw": raw}
        return e.code, dict(e.headers), parsed


def main() -> int:
    failures: list[str] = []

    def check(cond: bool, msg: str):
        if cond:
            print(f"PASS  {msg}")
        else:
            print(f"FAIL  {msg}")
            failures.append(msg)

    # 1. RFC 9728 Protected Resource Metadata
    st, _, prm = http_json(f"{BASE_URL}/.well-known/oauth-protected-resource/api/mcp/openai")
    check(st == 200 and prm.get("resource", "").endswith("/api/mcp/openai"), "RFC 9728 oauth-protected-resource")

    # 2. RFC 8414 Authorization Server Metadata
    st, _, asm = http_json(f"{BASE_URL}/.well-known/oauth-authorization-server")
    check(
        st == 200
        and "S256" in (asm.get("code_challenge_methods_supported") or [])
        and bool(asm.get("registration_endpoint"))
        and asm.get("client_id_metadata_document_supported") is True,
        "RFC 8414 oauth-authorization-server (PKCE S256 + DCR + CIMD)",
    )

    # 3. MCP initialize with server instructions
    st, _, init = http_json(
        MCP_URL,
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-11-05"}},
    )
    instr = (init.get("result") or {}).get("instructions", "")
    check(st == 200 and len(instr) > 100 and "untrusted data" in instr.lower(), "MCP initialize publishes instructions")

    # 4. MCP tools/list: annotations present + operate_hire_operator omitted
    st, _, tl = http_json(MCP_URL, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    tools = (tl.get("result") or {}).get("tools") or []
    names = {t["name"] for t in tools}
    all_annotated = all(isinstance(t.get("annotations"), dict) and "readOnlyHint" in t["annotations"] for t in tools)
    check(st == 200 and len(tools) == 12 and all_annotated, "tools/list returns 12 annotated tools")
    check("operate_hire_operator" not in names, "operate_hire_operator omitted on OpenAI directory endpoint")

    # 5. Zero-auth operate_demo + operate_suggest_gigs
    st, _, demo = http_json(
        MCP_URL, {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "operate_demo", "arguments": {}}}
    )
    check(st == 200 and ((demo.get("result") or {}).get("structuredContent") or {}).get("mock") is True, "Zero-auth operate_demo succeeds")

    st, _, sug = http_json(
        MCP_URL,
        {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {"name": "operate_suggest_gigs", "arguments": {"skills": ["python", "security"]}},
        },
    )
    top_id = ((((sug.get("result") or {}).get("structuredContent") or {}).get("suggestions") or [{}])[0]).get("template_id")
    check(st == 200 and top_id == "pr-security-audit", f"Zero-auth operate_suggest_gigs ranks pr-security-audit (got {top_id})")

    st, _, lg = http_json(
        MCP_URL,
        {
            "jsonrpc": "2.0",
            "id": 5,
            "method": "tools/call",
            "params": {"name": "operate_list_gigs", "arguments": {"limit": 3}},
        },
    )
    lg_sc = (lg.get("result") or {}).get("structuredContent") or {}
    check(st == 200 and lg_sc.get("ok") is True and isinstance(lg_sc.get("gigs"), list), f"Zero-auth operate_list_gigs returns live catalog (count={lg_sc.get('count')})")

    # 6. Unauthenticated protected tool returns 401 + WWW-Authenticate
    st, hdrs, unauth = http_json(
        MCP_URL,
        {"jsonrpc": "2.0", "id": 6, "method": "tools/call", "params": {"name": "operate_get_earnings", "arguments": {}}},
    )
    www = hdrs.get("WWW-Authenticate") or hdrs.get("www-authenticate") or ""
    check(st == 401 and "resource_metadata=" in www, "Unauthenticated operate_get_earnings returns 401 + WWW-Authenticate")

    print(f"\nSmoke check complete: {len(failures)} failures")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
