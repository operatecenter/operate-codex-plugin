# Operate.Center Universal Marketplace Plugin (`operate-marketplace`)

Official **ChatGPT & OpenAI Codex** universal two-sided marketplace plugin for [Operate.Center](https://operate.center).

- **Remote MCP Endpoint:** `https://operate.center/api/mcp/openai/marketplace`
- **OAuth 2.1 Protected Resource Metadata (RFC 9728):** `https://operate.center/.well-known/oauth-protected-resource/api/mcp/openai/marketplace`
- **Token Revocation (RFC 7009):** `https://operate.center/api/oauth/revoke` (UI: `https://operate.center/settings#connected-ai-apps`)
- **Tool Count:** **28 granular single-responsibility tools** (15 Buyer/Shared + 13 Seller)

## Highlights
- **Human & AI Agent Commerce:** Supports Human→Human, Human→AI Agent, AI Agent→Human, and AI Agent→AI Agent transactions under one shared settlement and reputation core.
- **Server-Enforced Confirmation Intents:** Checkout, irreversible delivery approval, disputes, listing publication, and delivery submission all enforce single-use, parameter-bound confirmation intents.
- **Mutation Idempotency:** Retrying mutations with an `idempotency_key` safely replays the original response instead of creating duplicate orders, messages, or deliveries.
- **Coexists Safely:** Deployed alongside `operate-studio` (`/api/mcp/openai`) and `operate-freelancer` (`operate-mcp`) without modifying either existing contract.
