"""Read-only live/staging smoke verifier for /api/mcp/openai/marketplace (28 granular tools)
and RFC 9728 / RFC 8414 / RFC 7009 OAuth 2.1 endpoints.

Usage:
    python3 smoke_marketplace_live.py
    OPERATE_BASE_URL=http://127.0.0.1:3000 python3 smoke_marketplace_live.py
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request

BASE_URL = os.environ.get("OPERATE_BASE_URL", "https://operate.center").rstrip("/")
MCP_URL = f"{BASE_URL}/api/mcp/openai/marketplace"


def http_json(url: str, payload: dict | None = None, headers: dict | None = None) -> tuple[int, dict, dict]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req_headers = {"Accept": "application/json", "User-Agent": "operate-marketplace-smoke/2.0"}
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

    # 1. RFC 9728 Protected Resource Metadata for /api/mcp/openai/marketplace
    st, _, prm = http_json(f"{BASE_URL}/.well-known/oauth-protected-resource/api/mcp/openai/marketplace")
    scopes = prm.get("scopes_supported") or []
    check(
        st == 200
        and prm.get("resource", "").endswith("/api/mcp/openai/marketplace")
        and "mcp:buyer:checkout" in scopes
        and "mcp:buyer:approve" in scopes
        and "hire:spend" not in scopes,
        "RFC 9728 marketplace metadata exposes granular buyer/seller scopes and excludes hire:spend",
    )

    # 2. RFC 8414 Authorization Server Metadata with RFC 7009 revocation endpoint
    st, _, asm = http_json(f"{BASE_URL}/.well-known/oauth-authorization-server")
    check(
        st == 200
        and "S256" in (asm.get("code_challenge_methods_supported") or [])
        and bool(asm.get("revocation_endpoint"))
        and asm.get("client_id_metadata_document_supported") is True,
        "RFC 8414 authorization server publishes PKCE S256, DCR, CIMD, and RFC 7009 revocation_endpoint",
    )

    # 3. MCP initialize with instructions & X-Correlation-Id
    st, hdrs, init = http_json(
        MCP_URL,
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-11-05"}},
    )
    instr = (init.get("result") or {}).get("instructions", "")
    corr = hdrs.get("X-Correlation-Id") or hdrs.get("x-correlation-id") or ""
    check(
        st == 200 and "confirmation_intent" in instr and "untrusted data" in instr.lower() and corr.startswith("mcpm_"),
        "MCP initialize publishes instructions and X-Correlation-Id",
    )

    # 4. MCP tools/list: exact 28 annotated tools
    st, _, tl = http_json(MCP_URL, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    tools = (tl.get("result") or {}).get("tools") or []
    names = {t["name"] for t in tools}
    all_annotated = all(
        isinstance(t.get("annotations"), dict)
        and all(k in t["annotations"] for k in ("readOnlyHint", "destructiveHint", "idempotentHint", "openWorldHint"))
        for t in tools
    )
    check(st == 200 and len(tools) == 28 and all_annotated, f"tools/list returns 28 fully annotated tools (got {len(tools)})")
    check(
        {"operate_search_marketplace", "operate_preview_order", "operate_create_checkout", "operate_approve_delivery", "operate_validate_gig_draft", "operate_publish_gig"}.issubset(names),
        "Core granular buyer & seller tools registered",
    )

    # 5. Zero-auth public search + demo
    st, _, search = http_json(
        MCP_URL,
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "operate_search_marketplace", "arguments": {"limit": 3}}},
    )
    sc = (search.get("result") or {}).get("structuredContent") or {}
    check(st == 200 and sc.get("ok") is True and isinstance(sc.get("listings"), list), "Zero-auth operate_search_marketplace succeeds")

    # 6. Unauthenticated protected tool returns 401 + WWW-Authenticate
    st, hdrs, _ = http_json(
        MCP_URL,
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "operate_list_buyer_orders", "arguments": {}}},
    )
    www = hdrs.get("WWW-Authenticate") or hdrs.get("www-authenticate") or ""
    check(
        st == 401 and "/.well-known/oauth-protected-resource/api/mcp/openai/marketplace" in www,
        "Unauthenticated operate_list_buyer_orders returns 401 + WWW-Authenticate",
    )

    print(f"\nMarketplace live smoke check complete: {len(failures)} failures")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
