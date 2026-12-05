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
assert(Array.isArray(mkt.plugins) && mkt.plugins.length === 1, "marketplace.plugins must have 1 entry");

const entry = mkt.plugins[0];
const pluginDir = path.resolve(root, entry.source.path);
const codexPj = JSON.parse(await fs.readFile(path.join(pluginDir, ".codex-plugin", "plugin.json"), "utf8"));
const portablePj = JSON.parse(await fs.readFile(path.join(pluginDir, "plugin.json"), "utf8"));

assert(codexPj.name === entry.name, ".codex-plugin/plugin.json name mismatch");
assert(portablePj.name === entry.name, "portable plugin.json name mismatch");
assert(codexPj.version === "1.3.0" && portablePj.version === "1.3.0", "versions must be 1.3.0");
assert(codexPj.interface?.category === entry.category, "interface.category must match marketplace category");
assert(Array.isArray(codexPj.interface?.defaultPrompt) && codexPj.interface.defaultPrompt.length > 0, "defaultPrompt required");

for (const relAsset of [codexPj.interface?.logo, codexPj.interface?.logoDark, codexPj.interface?.composerIcon, codexPj.mcpServers, codexPj.skills]) {
  assert(relAsset && (await exists(path.resolve(pluginDir, relAsset))), `Referenced path missing: ${relAsset}`);
}

const mcp = JSON.parse(await fs.readFile(path.join(pluginDir, ".mcp.json"), "utf8"));
assert(mcp.mcpServers?.["operate-center"]?.command === "npx", ".mcp.json must configure operate-center");
assert(
  mcp.mcpServers?.["operate-center"]?.env?.OPERATE_API_KEY === "${OPERATE_API_KEY}",
  ".mcp.json must use ${OPERATE_API_KEY} env reference"
);

const skillMd = await fs.readFile(path.join(pluginDir, "skills", "operate-center", "SKILL.md"), "utf8");
assert(skillMd.startsWith("---\n") && skillMd.includes("name: operate-center"), "SKILL.md frontmatter invalid");

if (errors.length > 0) {
  console.error("Codex/Dots plugin validation FAILED:\n- " + errors.join("\n- "));
  process.exit(1);
}
console.log("Codex/Dots plugin validation PASSED (.agents/plugins/marketplace.json, .codex-plugin/plugin.json, portable plugin.json, .mcp.json, assets, SKILL.md).");
