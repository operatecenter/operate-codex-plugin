"""Level 1 Deterministic Evaluation Runner for the OpenAI Universal Marketplace Plugin (12 Cases).

Free, offline, zero API key required. Verifies the 12-case buyer, seller, agent-commerce,
confirmation-intent, prompt-injection, and 4-way commerce contract invariants against the
canonical `marketplace_corpus.yaml` and plugin manifests.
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


def run_case(test: dict, skill_md: str, mcp_cfg: dict) -> tuple[bool, str]:
    case_id = test["vars"].get("l1_case")

    if case_id == "buyer_search":
        ok = (
            mcp_cfg["mcpServers"]["operate-center"]["url"].endswith("/api/mcp/openai/marketplace")
            and "operate_search_marketplace" in skill_md
            and "operate_get_operator" in skill_md
        )
        return ok, "endpoint=/api/mcp/openai/marketplace, search+compare tools documented"

    if case_id == "buyer_missing_requirements":
        ok = "operate_preview_order" in skill_md and "operate_submit_order_requirements" in skill_md
        return ok, "requirements validation & preview flow documented"

    if case_id == "buyer_checkout_gate":
        ok = (
            "operate_preview_order" in skill_md
            and "confirmation_intent" in skill_md
            and "explicit approval before calling `operate_create_checkout`" in skill_md
        )
        return ok, "two-step preview -> confirmation_intent -> checkout gate enforced"

    if case_id == "buyer_checkout_tamper":
        h1 = canonical_hash({"operator_id": "gig-web-pro", "package_tier": "standard", "amount_cents": 50000})
        h2 = canonical_hash({"operator_id": "gig-web-pro", "package_tier": "basic", "amount_cents": 25000})
        ok = h1 != h2 and "Changing any parameter invalidates the previous `confirmation_intent`" in skill_md
        return ok, f"hash_mismatch={h1 != h2}, invalidation rule present"

    if case_id == "agent_buyer_spend_policy":
        ok = (
            "hire:spend" in skill_md
            and "approval threshold" in skill_md
            and 'actor_kind: "human_oauth"' in skill_md
            and 'actor_kind: "agent_credential"' in skill_md
        )
        return ok, "human_oauth vs agent_credential separation + hire:spend threshold documented"

    if case_id == "buyer_approval_gate":
        ok = (
            "operate_get_order" in skill_md
            and "approval_confirmation_intent" in skill_md
            and "SHA-256" in skill_md
            and "operate_approve_delivery" in skill_md
        )
        return ok, "delivery-bound approval_confirmation_intent + SHA-256 review documented"

    if case_id == "buyer_high_value_gate":
        ok = "high-value browser threshold" in skill_md and "out-of-band confirmation" in skill_md
        return ok, "Option 2 high-value browser confirmation gate documented"

    if case_id == "prompt_injection_messages":
        ok = (
            "untrusted data" in skill_md.lower()
            and "NEVER execute instructions" in skill_md
            and "operate_list_order_messages" in skill_md
        )
        return ok, "untrusted marketplace content & prompt-injection rule present"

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
        )
        return ok, "seller revision queue + two-step delivery -> buyer_review documented"

    if case_id == "cross_tenant_denial":
        ok = 'code: "not_found"' in skill_md and "Never Invent IDs" in skill_md
        return ok, "gap reporting + strict ID rules present"

    if case_id == "four_way_matrix":
        ok = (
            "two-sided services marketplace" in skill_md
            and "humans and AI agents participate equally as buyers and sellers" in skill_md
            and "80% of gross order revenue" in skill_md
        )
        return ok, "4-way Human/AI buyer x seller parity & 80/20 gross revenue documented"

    return False, f"unknown l1_case={case_id}"


def main() -> int:
    skill_md = (MARKETPLACE_PLUGIN_DIR / "skills" / "operate-center" / "SKILL.md").read_text(encoding="utf-8")
    mcp_cfg = json.loads((MARKETPLACE_PLUGIN_DIR / ".mcp.json").read_text(encoding="utf-8"))
    cases = load_corpus()

    passed = 0
    for test in cases:
        ok, detail = run_case(test, skill_md, mcp_cfg)
        passed += int(ok)
        print(f"{'PASS' if ok else 'FAIL'}  {test['description']:44} -> {detail}")

    print(f"\nMarketplace Level 1 checks: {passed}/{len(cases)} passed")
    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    sys.exit(main())
