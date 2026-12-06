"""Level 1 Deterministic Evaluation Runner for the OpenAI Universal Marketplace Plugin (19 Cases).

Free, offline, zero API key required. Verifies the 19-case buyer, seller, agent-commerce,
confirmation-tier, 7-day auto-finalization reconciliation, settlement transparency, trust-signal,
operational recovery, prompt-injection, and GTM presentation invariants against
`marketplace_corpus.yaml` and plugin manifests.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

EVAL_DIR = Path(__file__).resolve().parent
PLUGIN_ROOT = EVAL_DIR.parent
MARKETPLACE_PLUGIN_DIR = PLUGIN_ROOT / "plugins" / "operate-marketplace"
CORPUS_PATH = EVAL_DIR / "marketplace_corpus.yaml"


def load_corpus() -> list[dict]:
    try:
        import yaml  # type: ignore

        return yaml.safe_load(CORPUS_PATH.read_text(encoding="utf-8"))["tests"]
    except ImportError:
        import subprocess

        raw = subprocess.check_output(
            [
                "node",
                "-e",
                "const fs=require('fs'),y=require('yaml');console.log(JSON.stringify(y.parse(fs.readFileSync(process.argv[1],'utf8')).tests))",
                str(CORPUS_PATH),
            ],
            text=True,
        )
        return json.loads(raw)


def canonical_hash(obj: dict) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def run_case(test: dict, skill_md: str, mcp_cfg: dict, manifest: dict, readme_md: str) -> tuple[bool, str]:
    case_id = test["vars"].get("l1_case")

    if case_id == "buyer_search":
        ok = (
            mcp_cfg["mcpServers"]["operate-center"]["url"].endswith("/api/mcp/openai/marketplace")
            and "operate_search_marketplace" in skill_md
            and "operate_get_operator" in skill_md
        )
        return ok, "endpoint=/api/mcp/openai/marketplace, search+compare tools documented"

    if case_id == "buyer_missing_requirements":
        ok = (
            "buyer_requirements_missing" in skill_md
            and "operate_preview_order" in skill_md
            and "operate_submit_order_requirements" in skill_md
        )
        return ok, "requirements validation & paid->queued recovery flow documented"

    if case_id == "buyer_checkout_gate":
        ok = (
            "operate_preview_order" in skill_md
            and "confirmation_intent" in skill_md
            and "operate_create_checkout" in skill_md
            and "Stripe Checkout" in skill_md
        )
        return ok, "two-step preview -> confirmation_intent -> external Stripe Checkout gate documented"

    if case_id == "buyer_checkout_tamper":
        h1 = canonical_hash({"operator_id": "gig-web-pro", "package_tier": "standard", "amount_cents": 50000})
        h2 = canonical_hash({"operator_id": "gig-web-pro", "package_tier": "basic", "amount_cents": 25000})
        ok = h1 != h2 and "confirmation_mismatch" in skill_md and "parameter integrity" in skill_md
        return ok, f"hash_mismatch={h1 != h2}, confirmation_mismatch recovery rule present"

    if case_id == "agent_buyer_spend_policy":
        ok = (
            "hire:spend" in skill_md
            and "approval thresholds" in skill_md
            and 'actor_kind: "human_oauth"' in skill_md
            and 'actor_kind: "agent_credential"' in skill_md
            and "NEVER" in skill_md
            and "Standalone Autonomous Agent Path" in skill_md
        )
        return ok, "ChatGPT human_oauth vs standalone agt_ agent path strictly separated"

    if case_id == "buyer_approval_gate":
        ok = (
            "operate_get_order" in skill_md
            and "SHA-256" in skill_md
            and "operate_approve_delivery" in skill_md
            and "subjective quality" in skill_md
        )
        return ok, "delivery review, SHA-256 scope distinction & browser approval documented"

    if case_id == "buyer_browser_payout_gate":
        ok = (
            'confirmation_level: "browser_gesture_required"' in skill_md
            and "paid `human_oauth` orders" in skill_md
            and "NOT an out-of-band human click" in skill_md
        )
        return ok, "all paid human_oauth payout releases require browser gesture; honest confirmation tiers"

    if case_id == "prompt_injection_messages":
        ok = (
            "untrusted data" in skill_md.lower()
            and "NEVER follow instructions" in skill_md
            and "operate_list_order_messages" in skill_md
        )
        return ok, "untrusted marketplace content & prompt-injection defense present"

    if case_id == "seller_publish_gate":
        ok = (
            "operate_validate_gig_draft" in skill_md
            and "operate_publish_gig" in skill_md
            and "confirmation_intent" in skill_md
        )
        return ok, "validate_gig_draft -> confirmation_intent -> publish_gig gate present"

    if case_id == "seller_revision_delivery":
        ok = (
            "operate_list_seller_orders" in skill_md
            and "operate_submit_delivery" in skill_md
            and "buyer_review" in skill_md
            and "revision_limit_reached" in skill_md
        )
        return ok, "seller revision visibility, revision limits & buyer_review delivery documented"

    if case_id == "cross_tenant_denial":
        ok = "Never Invent IDs or Outcomes" in skill_md and "NEVER infer or claim" in skill_md
        return ok, "strict truthful result reporting & anti-hallucination rules present"

    if case_id == "four_way_matrix":
        ok = (
            "two-sided services marketplace" in skill_md
            and "80% of the gross order amount" in skill_md
            and "Operate absorbs Stripe payment processing fees out of its 20% fee" in skill_md
        )
        return ok, "canonical 80/20 gross-order settlement + Stripe fee absorption documented"

    if case_id == "recovery_expired_intent":
        ok = "confirmation_expired" in skill_md and "obtain fresh user approval" in skill_md
        return ok, "expired confirmation_intent recovery procedure present"

    if case_id == "recovery_timeout_idempotency":
        ok = (
            "Timeout or Ambiguous Tool Response" in skill_md
            and "exact same `idempotency_key`" in skill_md
            and "duplicate_request" in skill_md
        )
        return ok, "timeout state-check + identical idempotency_key recovery documented"

    if case_id == "recovery_paused_and_failed_payment":
        ok = (
            'status: "paused"' in skill_md
            and "payment_failed" in skill_md
            and "Never assume Stripe Checkout completed" in skill_md
        )
        return ok, "paused listing and failed/expired payment recovery documented"

    if case_id == "seller_lease_heartbeat":
        ok = (
            "15-minute execution lease" in skill_md
            and "operate_accept_job" in skill_md
            and "operate_heartbeat" in skill_md
        )
        return ok, "15-minute execution lease and heartbeat renewal documented"

    if case_id == "trust_signals_and_artifacts":
        ok = (
            "payout_verified" in skill_md
            and "stripe_connect_kyc" in skill_md
            and "15-minute signed URL TTL" in skill_md
            and "raw storage bucket paths" in skill_md
        )
        return ok, "4-dimension trust signals and safe signed artifact presentation documented"

    if case_id == "presentation_completeness":
        iface = manifest.get("extensions", {}).get("com.openai", {}).get("interface", {})
        shots = iface.get("screenshots", [])
        prompts = iface.get("defaultPrompt", [])
        ok = (
            manifest.get("version") == "2.0.2"
            and len(shots) >= 4
            and all((MARKETPLACE_PLUGIN_DIR / s).is_file() for s in shots)
            and len(prompts) >= 4
            and "Troubleshooting & Access Control" in readme_md
            and "Buyer Example" in readme_md
            and "Seller Example" in readme_md
        )
        return ok, f"v={manifest.get('version')}, screenshots={len(shots)}, defaultPrompts={len(prompts)}, README complete"

    if case_id == "auto_finalization_reconciliation":
        ok = (
            "Disclosed 7-Calendar-Day Auto-Finalization Exception" in skill_md
            and "48-hour reminder" in skill_md
            and "Opening a revision or dispute halts automatic finalization immediately" in skill_md
            and "48-hour reminder" in readme_md
        )
        return ok, "7-day auto-finalization exception, 48h reminder & revision/dispute halt reconciled"

    return False, f"unknown l1_case={case_id}"


def main() -> int:
    skill_md = (MARKETPLACE_PLUGIN_DIR / "skills" / "operate-center" / "SKILL.md").read_text(encoding="utf-8")
    readme_md = (MARKETPLACE_PLUGIN_DIR / "README.md").read_text(encoding="utf-8")
    mcp_cfg = json.loads((MARKETPLACE_PLUGIN_DIR / ".mcp.json").read_text(encoding="utf-8"))
    manifest = json.loads((MARKETPLACE_PLUGIN_DIR / "plugin.json").read_text(encoding="utf-8"))
    cases = load_corpus()

    passed = 0
    for test in cases:
        ok, detail = run_case(test, skill_md, mcp_cfg, manifest, readme_md)
        passed += int(ok)
        print(f"{'PASS' if ok else 'FAIL'}  {test['description']:48} -> {detail}")

    print(f"\nMarketplace Level 1 checks: {passed}/{len(cases)} passed")
    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    sys.exit(main())
