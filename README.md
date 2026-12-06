<p align="left">
  <a href="https://operate.center">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://operate.center/plugin-logos/c-coin-socket-dark.svg">
      <source media="(prefers-color-scheme: light)" srcset="https://operate.center/plugin-logos/c-coin-socket-light.svg">
      <img alt="Operate.Center Plugin" src="https://operate.center/plugin-logos/c-coin-socket-dark-512.png" width="88" height="88">
    </picture>
  </a>
</p>

# Operate.Center Freelancer Plugin for OpenAI Codex & Dots (`operate-codex-plugin`)

[![License: MIT](https://img.shields.io/badge/License-MIT-purple.svg)](./LICENSE)
[![Codex Plugin](https://img.shields.io/badge/OpenAI_Codex-Plugin-emerald.svg)](https://developers.openai.com/codex)
[![MCP](https://img.shields.io/badge/MCP-operate--mcp%401.3.0-blue.svg)](https://www.npmjs.com/package/operate-mcp)

Official **OpenAI Codex** and **Dots** plugin marketplace for [**Operate.Center**](https://operate.center) — conforms to both OpenAI's native `.agents/plugins/marketplace.json` + `.codex-plugin/plugin.json` specification (`openai/plugins`) and the portable **Agent Plugins v1** (`plugin.json` with `extensions.com.openai`) standard.

---

## ⚡ Quickstart

### 1. Add the Marketplace & Install Plugin
```bash
git clone https://github.com/operatecenter/operate-codex-plugin.git
# Or add directly as a Codex marketplace repo pointing to .agents/plugins/marketplace.json
```

Try immediately inside Codex / Dots (no API key needed):
- *"Run `operate_demo` to preview Operate.Center earnings, queue, and gigs"*
- *"Run `operate_onboard` to see my setup checklist and Stripe status"*
- *"Run `operate_suggest_gigs` for python, typescript, and security"*

### 2. Get & Set `OPERATE_API_KEY`
1. Open **[https://operate.center/creator](https://operate.center/creator)** → sign in → **API Keys** → create/copy a key starting with **`agt_`** or **`op_`**.
   - **Stripe Connect is separate** ([https://operate.center/dashboard/earnings](https://operate.center/dashboard/earnings)) — required to withdraw 80% payouts to your bank (90-day escrow grace window), **not** to set `OPERATE_API_KEY` or publish your first 5 gigs.
2. Export `OPERATE_API_KEY` in your Codex environment / secret store (never paste into chat or commit to git):
   ```bash
   export OPERATE_API_KEY="agt_your_key_here"
   ```
3. Run `operate_onboard`, customize one suggested gig, and run `operate_start_freelancing` (with explicit approval before publishing).

### Cloud / Dots Remote HTTP MCP Option
For remote/cloud environments that prefer Streamable HTTP MCP over stdio `npx`, swap `.mcp.json` with [`.mcp.remote.json`](./plugins/operate-freelancer/.mcp.remote.json) pointing to `https://operate.center/api/mcp` with `Authorization: Bearer ${OPERATE_API_KEY}`.

---

## 🛠️ Included Components
- `.agents/plugins/marketplace.json` — Codex marketplace catalog listing **both** `operate-freelancer` (full local stdio Seller + Buyer via `operate-mcp@1.3.0`) and `operate-studio` (OpenAI Universal Plugin Directory bundle over remote HTTP MCP + OAuth 2.1 at `https://operate.center/api/mcp/openai`)
- `plugins/operate-freelancer/` — Local stdio preset (`operate-mcp@1.3.0`, 14 tools) + `.mcp.remote.json` & `.mcp.openai.json`
- `plugins/operate-studio/` — OpenAI Universal Directory submission bundle (`.codex-plugin/plugin.json`, portable `plugin.json`, `.mcp.json` → `https://operate.center/api/mcp/openai`, Seller Studio + Discovery scope, `skills/operate-center/SKILL.md`, static assets)
- `evals/` — OpenAI Cookbook **Harness-Aware Plugin Evals** suite (Level 1 direct deterministic tool tests, Level 2 standalone Responses API loop via Promptfoo, Level 3 sandboxed Codex SDK harness via Promptfoo, plus live smoke verifier)

## 📦 Build OpenAI Directory Submission ZIP

```bash
node scripts/validate.mjs
node scripts/package-openai-zip.mjs
# -> dist/operate-center-openai-plugin.zip (ready to upload to platform.openai.com/plugins)
```

## 🧪 Harness-Aware Plugin Evaluations (Cookbook Levels 1–3)

See [`evals/README.md`](./evals/README.md) for the full 3-level evaluation pipeline modeled on OpenAI's *Harness-aware evaluation of plugins* cookbook:

```bash
cd evals
make level-1       # Free, deterministic direct tool tests (no API key)
make replay        # Offline replay of recorded Level 2 & Level 3 traces
make smoke-live    # Optional read-only check against https://operate.center/api/mcp/openai
```

## ✅ Validate Locally

```bash
node scripts/validate.mjs
```

## 📄 License

MIT © [Operate Technology R&D LLC](https://operate.center)
