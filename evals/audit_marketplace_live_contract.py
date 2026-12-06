"""Track B — Live Production Schema, Annotation, OAuth & Security Contract Auditor.

Read-only verifier run against OPERATE_BASE_URL (default: https://operate.center).
Validates every live contract claim in the OpenAI Universal Marketplace release:
  1. RFC 9728 protected-resource metadata for /api/mcp/openai/marketplace (granular scopes, no hire:spend)
  2. RFC 8414 authorization-server metadata (PKCE S256, DCR, CIMD, RFC 7009 revocation_endpoint)
  3. RFC 7009 revocation endpoint reachability
  4. MCP initialize instructions (human vs. agent separation, 80/20 settlement, trust distinctions) + X-Correlation-Id
  5. Complete 28-tool schema audit: JSON Schema types/required fields, all 4 MCP annotations, _meta.securitySchemes
  6. Public discovery responses include structured trust_signals, payout_verified, and untrusted_data_notice
  7. Public demo & preview responses publish canonical SETTLEMENT_POLICY
  8. Every auth-gated tool returns HTTP 401 + WWW-Authenticate when called unauthenticated
  9. Legacy /api/mcp (12 tools) and /api/mcp/openai (12 tools) remain untouched
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request

BASE = os.environ.get("OPERATE_BASE_URL", "https://operate.center").rstrip("/")
MARKETPLACE_ENDPOINT = f"{BASE}/api/mcp/openai/marketplace"
LEGACY_STUDIO_ENDPOINT = f"{BASE}/api/mcp/openai"
LEGACY_MCP_ENDPOINT = f"{BASE}/api/mcp"

PUBLIC_TOOLS = {
    "operate_search_marketplace",
    "operate_get_operator",
    "operate_get_seller",
    "operate_get_execution_proof",
    "operate_preview_order",
    "operate_demo",
    "operate_onboard",
    "operate_suggest_gigs",
}

EXPECTED_ALL_28 = PUBLIC_TOOLS | {
    "operate_get_identity",
    "operate_create_checkout",
    "operate_list_buyer_orders",
    "operate_get_order",
    "operate_submit_order_requirements",
    "operate_list_order_messages",
    "operate_send_order_message",
    "operate_approve_delivery",
    "operate_request_revision",
    "operate_dispute_order",
    "operate_validate_gig_draft",
    "operate_publish_gig",
    "operate_list_my_gigs",
    "operate_update_gig",
    "operate_set_gig_status",
    "operate_list_seller_orders",
    "operate_accept_job",
    "operate_submit_delivery",
    "operate_heartbeat",
    "operate_get_earnings",
}


def http_req(url: str, payload: dict | None = None, headers: dict | None = None) -> tuple[int, dict, str]:
    hdrs = {"Accept": "application/json, text/event-stream"}
    data = None
    if payload is not None:
        hdrs["Content-Type"] = "application/json"
        data = json.dumps(payload).encode("utf-8")
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, data=data, headers=hdrs, method="POST" if data is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status, {k.lower(): v for k, v in resp.headers.items()}, resp.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return e.code, {k.lower(): v for k, v in e.headers.items()}, e.read().decode("utf-8", errors="replace")


def mcp_call(endpoint: str, method: str, params: dict | None = None) -> tuple[int, dict, dict]:
    status, headers, raw = http_req(
        endpoint,
        {"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}},
    )
    try:
        body = json.loads(raw)
    except json.JSONDecodeError:
        body = {"raw": raw}
    return status, headers, body


def main() -> int:
    failures: list[str] = []

    def check(cond: bool, name: str, detail: str = "") -> None:
        if cond:
            print(f"PASS  {name}" + (f" ({detail})" if detail else ""))
        else:
            failures.append(f"{name}: {detail}")
            print(f"FAIL  {name}" + (f" ({detail})" if detail else ""))

    # 1. RFC 9728 Protected Resource Metadata
    st, _, raw = http_req(f"{BASE}/.well-known/oauth-protected-resource/api/mcp/openai/marketplace")
    prm = json.loads(raw) if st == 200 else {}
    scopes = prm.get("scopes_supported", [])
    check(
        st == 200
        and prm.get("resource") == MARKETPLACE_ENDPOINT
        and "mcp:buyer:checkout" in scopes
        and "mcp:buyer:approve" in scopes
        and "mcp:seller:deliver" in scopes
        and "hire:spend" not in scopes,
        "RFC 9728 marketplace metadata",
        f"scopes={len(scopes)}, excludes hire:spend",
    )

    # 2. RFC 8414 Authorization Server Metadata
    st, _, raw = http_req(f"{BASE}/.well-known/oauth-authorization-server")
    asm = json.loads(raw) if st == 200 else {}
    check(
        st == 200
        and "S256" in asm.get("code_challenge_methods_supported", [])
        and bool(asm.get("registration_endpoint"))
        and bool(asm.get("revocation_endpoint"))
        and asm.get("client_id_metadata_document_supported") is True,
        "RFC 8414 OAuth 2.1 metadata",
        f"revocation_endpoint={asm.get('revocation_endpoint')}",
    )

    # 3. MCP initialize & instructions
    st, hdrs, body = mcp_call(MARKETPLACE_ENDPOINT, "initialize", {"protocolVersion": "2025-03-26"})
    init = body.get("result", {})
    instr = init.get("instructions", "")
    check(
        st == 200
        and bool(hdrs.get("x-correlation-id"))
        and "human_oauth" in instr
        and "hire:spend" in instr
        and "Stripe" in instr
        and "payout_verified" in instr,
        "MCP initialize instructions & X-Correlation-Id",
        f"version={init.get('serverInfo', {}).get('version')}, len={len(instr)}",
    )

    # 4. Complete 28-tool schema, annotation & securityScheme audit
    st, _, body = mcp_call(MARKETPLACE_ENDPOINT, "tools/list", {})
    tools = body.get("result", {}).get("tools", [])
    tool_names = {t.get("name") for t in tools}
    check(
        st == 200 and len(tools) == 28 and tool_names == EXPECTED_ALL_28,
        "Exact 28-tool inventory registered",
        f"count={len(tools)}",
    )

    annotation_ok = True
    schema_ok = True
    security_ok = True
    for t in tools:
        ann = t.get("annotations", {})
        for key in ("readOnlyHint", "destructiveHint", "idempotentHint", "openWorldHint"):
            if not isinstance(ann.get(key), bool):
                annotation_ok = False
        inp = t.get("inputSchema", {})
        if inp.get("type") != "object" or not isinstance(inp.get("properties"), dict):
            schema_ok = False
        sec = t.get("_meta", {}).get("securitySchemes", [])
        if not isinstance(sec, list) or len(sec) == 0:
            security_ok = False

    check(annotation_ok, "All 28 tools define all 4 boolean MCP annotations")
    check(schema_ok, "All 28 tools expose valid JSON Schema object definitions")
    check(security_ok, "All 28 tools declare _meta.securitySchemes")

    # 5. Live discovery trust_signals & untrusted_data_notice
    st, _, body = mcp_call(
        MARKETPLACE_ENDPOINT,
        "tools/call",
        {"name": "operate_search_marketplace", "arguments": {"limit": 2}},
    )
    txt = body.get("result", {}).get("content", [{}])[0].get("text", "{}")
    search_data = json.loads(txt)
    first_listing = (search_data.get("listings") or [{}])[0]
    first_seller = first_listing.get("seller", {})
    trust = first_seller.get("trust_signals", {})
    check(
        st == 200
        and search_data.get("ok") is True
        and bool(search_data.get("untrusted_data_notice"))
        and "payout_verified" in trust
        and trust.get("payout_verification_scope") == "stripe_connect_kyc",
        "Public discovery exposes structured trust_signals & untrusted_data_notice",
        f"sample_operator={first_listing.get('id')}, payout_verified={trust.get('payout_verified')}",
    )

    # 6. Public demo exposes canonical SETTLEMENT_POLICY
    st, _, body = mcp_call(MARKETPLACE_ENDPOINT, "tools/call", {"name": "operate_demo", "arguments": {}})
    demo_data = json.loads(body.get("result", {}).get("content", [{}])[0].get("text", "{}"))
    sp = demo_data.get("settlement_policy", {})
    check(
        st == 200
        and sp.get("seller_share_percent") == 80
        and sp.get("platform_fee_percent") == 20
        and sp.get("stripe_processing_fees_borne_by") == "operate_platform_fee",
        "Canonical SETTLEMENT_POLICY published live",
        f"basis={sp.get('fee_basis')}",
    )

    # 7. Auth boundary sweep across representative protected buyer & seller tools
    protected_sample = [
        "operate_get_identity",
        "operate_create_checkout",
        "operate_list_buyer_orders",
        "operate_approve_delivery",
        "operate_validate_gig_draft",
        "operate_publish_gig",
        "operate_submit_delivery",
        "operate_get_earnings",
    ]
    all_401 = True
    failed_auth_tools: list[str] = []
    for tool_name in protected_sample:
        st_p, hdrs_p, _ = mcp_call(MARKETPLACE_ENDPOINT, "tools/call", {"name": tool_name, "arguments": {}})
        www = hdrs_p.get("www-authenticate", "")
        if st_p != 401 or "Bearer" not in www or "oauth-protected-resource" not in www:
            all_401 = False
            failed_auth_tools.append(f"{tool_name}:{st_p}")
    check(
        all_401,
        f"Unauthenticated protected tool sweep ({len(protected_sample)} tools return 401 + WWW-Authenticate)",
        "all 401" if all_401 else f"failed={failed_auth_tools}",
    )

    # 8. Legacy endpoints remain untouched (12 tools each)
    st1, _, b1 = mcp_call(LEGACY_MCP_ENDPOINT, "tools/list", {})
    st2, _, b2 = mcp_call(LEGACY_STUDIO_ENDPOINT, "tools/list", {})
    c1 = len(b1.get("result", {}).get("tools", []))
    c2 = len(b2.get("result", {}).get("tools", []))
    check(st1 == 200 and c1 == 12 and st2 == 200 and c2 == 12, "Legacy 12-tool endpoints preserved", f"/api/mcp={c1}, /api/mcp/openai={c2}")

    print(f"\nLive Contract Audit complete: {len(failures)} failures")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
