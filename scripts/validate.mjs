#!/usr/bin/env node
import { promises as fs } from "node:fs";
import path from "node:path";

const root = process.cwd();
const errors = [];
const assert = (cond, msg) => {
  if (!cond) errors.push(msg);
};
const exists = async (p) => {
  try {
    await fs.access(p);
    return true;
  } catch {
    return false;
  }
};

const mkt = JSON.parse(await fs.readFile(path.join(root, ".agents", "plugins", "marketplace.json"), "utf8"));
assert(mkt.name === "operate-center", "marketplace.name must be operate-center");
assert(Array.isArray(mkt.plugins) && mkt.plugins.length >= 2, "marketplace.plugins must list operate-freelancer and operate-studio");

const expectedNames = new Set(["operate-freelancer", "operate-studio", "operate-marketplace"]);
for (const name of expectedNames) {
  assert(mkt.plugins.some((p) => p.name === name), `marketplace.plugins missing entry: ${name}`);
}

for (const entry of mkt.plugins) {
  const pluginDir = path.resolve(root, entry.source.path);
  const codexPj = JSON.parse(await fs.readFile(path.join(pluginDir, ".codex-plugin", "plugin.json"), "utf8"));
  const portablePj = JSON.parse(await fs.readFile(path.join(pluginDir, "plugin.json"), "utf8"));

  assert(codexPj.name === entry.name, `${entry.name}: .codex-plugin/plugin.json name mismatch`);
  assert(portablePj.name === entry.name, `${entry.name}: portable plugin.json name mismatch`);
  assert(codexPj.version === portablePj.version, `${entry.name}: version mismatch between manifests`);
  assert(codexPj.interface?.category === entry.category, `${entry.name}: interface.category must match marketplace category`);
  assert(Array.isArray(codexPj.interface?.defaultPrompt) && codexPj.interface.defaultPrompt.length > 0, `${entry.name}: defaultPrompt required`);

  for (const relAsset of [codexPj.interface?.logo, codexPj.interface?.logoDark, codexPj.interface?.composerIcon, codexPj.mcpServers, codexPj.skills]) {
    assert(relAsset && (await exists(path.resolve(pluginDir, relAsset))), `${entry.name}: referenced path missing: ${relAsset}`);
  }

  const mcp = JSON.parse(await fs.readFile(path.join(pluginDir, ".mcp.json"), "utf8"));
  const skillMd = await fs.readFile(path.join(pluginDir, "skills", "operate-center", "SKILL.md"), "utf8");
  assert(skillMd.startsWith("---\n") && skillMd.includes("name: operate-center"), `${entry.name}: SKILL.md frontmatter invalid`);

  if (entry.name === "operate-freelancer") {
    assert(mcp.mcpServers?.["operate-center"]?.command === "npx", "operate-freelancer .mcp.json must configure npx operate-mcp");
    assert(
      mcp.mcpServers?.["operate-center"]?.env?.OPERATE_API_KEY === "${OPERATE_API_KEY}",
      "operate-freelancer .mcp.json must use ${OPERATE_API_KEY} env reference"
    );
  }

  if (entry.name === "operate-studio") {
    const serverCfg = mcp.mcpServers?.["operate-center"];
    assert(serverCfg?.type === "http", "operate-studio .mcp.json must use remote HTTP MCP transport");
    assert(
      serverCfg?.url === "https://operate.center/api/mcp/openai",
      "operate-studio .mcp.json must target https://operate.center/api/mcp/openai"
    );
    assert(!skillMd.includes("operate_hire_operator") && !skillMd.includes("operate_hire_gig"), "operate-studio SKILL.md must omit digital-service buyer checkout tools");
    assert(codexPj.interface?.privacyPolicyURL === "https://operate.center/privacy", "operate-studio privacyPolicyURL required");
    assert(codexPj.interface?.termsOfServiceURL === "https://operate.center/terms", "operate-studio termsOfServiceURL required");
  }

  if (entry.name === "operate-marketplace") {
    const serverCfg = mcp.mcpServers?.["operate-center"];
    assert(serverCfg?.type === "http", "operate-marketplace .mcp.json must use remote HTTP MCP transport");
    assert(
      serverCfg?.url === "https://operate.center/api/mcp/openai/marketplace",
      "operate-marketplace .mcp.json must target https://operate.center/api/mcp/openai/marketplace"
    );
    const openAiAuth = serverCfg?.extensions?.["com.openai"]?.auth;
    assert(openAiAuth?.type === "mixed", "operate-marketplace .mcp.json must declare extensions.com.openai.auth.type = 'mixed'");
    assert(
      openAiAuth?.authorizationUrl === "https://operate.center/api/oauth/authorize" &&
        openAiAuth?.tokenUrl === "https://operate.center/api/oauth/token" &&
        openAiAuth?.registrationUrl === "https://operate.center/api/oauth/register",
      "operate-marketplace .mcp.json must declare verified production OAuth 2.1 endpoints"
    );
    assert(
      Array.isArray(openAiAuth?.scopes) &&
        openAiAuth.scopes.includes("mcp:read") &&
        !openAiAuth.scopes.includes("hire:spend"),
      "operate-marketplace .mcp.json scopes must include granular marketplace scopes and exclude hire:spend"
    );
    assert(skillMd.includes("confirmation_intent"), "operate-marketplace SKILL.md must document server-enforced confirmation_intent protocol");
    assert(skillMd.toLowerCase().includes("untrusted data"), "operate-marketplace SKILL.md must document untrusted data handling");
    assert(skillMd.includes("browser_gesture_required"), "operate-marketplace SKILL.md must distinguish browser-verified gestures from conversational confirmations");
    assert(codexPj.interface?.privacyPolicyURL === "https://operate.center/privacy", "operate-marketplace privacyPolicyURL required");
    assert(codexPj.interface?.termsOfServiceURL === "https://operate.center/terms", "operate-marketplace termsOfServiceURL required");
    assert(
      Array.isArray(codexPj.interface?.screenshots) && codexPj.interface.screenshots.length >= 3,
      "operate-marketplace must include real product screenshots in interface.screenshots"
    );
    for (const relShot of codexPj.interface?.screenshots || []) {
      assert(await exists(path.resolve(pluginDir, relShot)), `operate-marketplace screenshot missing: ${relShot}`);
    }
    assert(
      Array.isArray(codexPj.interface?.defaultPrompt) && codexPj.interface.defaultPrompt.length >= 4,
      "operate-marketplace must include at least 4 buyer/seller defaultPrompt examples"
    );
  }
}

if (errors.length > 0) {
  console.error("Codex/OpenAI plugin validation FAILED:\n- " + errors.join("\n- "));
  process.exit(1);
}
console.log("Codex/OpenAI plugin validation PASSED (operate-freelancer + operate-studio + operate-marketplace manifests, .mcp.json, assets, SKILL.md).");
