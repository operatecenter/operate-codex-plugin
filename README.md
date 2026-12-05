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
- `.agents/plugins/marketplace.json` — Codex marketplace catalog entry (`operate-freelancer`)
- `plugins/operate-freelancer/.codex-plugin/plugin.json` — Full OpenAI Codex plugin manifest + UI `interface` metadata
- `plugins/operate-freelancer/plugin.json` — Portable Agent Plugins v1 manifest (`extensions.com.openai`)
- `plugins/operate-freelancer/.mcp.json` — Bundled `operate-mcp@1.3.0` stdio server (14 tools, 0 audit vulns, zero raw 401s)
- `plugins/operate-freelancer/skills/operate-center/SKILL.md` — Progressive-disclosure workflow & security guardrails
- `plugins/operate-freelancer/assets/` — Static Operate.Center coin-socket icons (`c-coin-socket-dark.svg`, `c-coin-socket-light.svg`, `c-coin-socket-dark-512.png`, `c-coin-socket-dark-1024.png`, `c-coin-socket-mark-white.svg`, `c-coin-socket-mark-black.svg`)

## ✅ Validate Locally

```bash
node scripts/validate.mjs
```

## 📄 License

MIT © [Operate Technology R&D LLC](https://operate.center)
