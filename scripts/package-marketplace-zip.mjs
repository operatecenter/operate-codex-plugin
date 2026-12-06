#!/usr/bin/env node
/**
 * Builds and verifies the OpenAI Universal Marketplace Plugin ZIP archive
 * from `plugins/operate-marketplace/` -> `dist/operate-center-marketplace-openai-plugin.zip`.
 *
 * Keeps `scripts/package-openai-zip.mjs` (`operate-studio`) 100% untouched for coexistence.
 */
import { promises as fs } from "node:fs";
import path from "node:path";
import { execFileSync } from "node:child_process";

const root = process.cwd();
const pluginDir = path.join(root, "plugins", "operate-marketplace");
const distDir = path.join(root, "dist");
const outZip = path.join(distDir, "operate-center-marketplace-openai-plugin.zip");

const REQUIRED_FILES = [
  "plugin.json",
  ".codex-plugin/plugin.json",
  ".mcp.json",
  "skills/operate-center/SKILL.md",
  "README.md",
  "LICENSE",
  "assets/c-coin-socket-dark-512.png",
  "assets/c-coin-socket-dark.svg",
  "assets/c-coin-socket-mark-white.svg",
  "assets/screenshots/01-marketplace-discovery.png",
  "assets/screenshots/02-provider-detail.png",
  "assets/screenshots/03-seller-storefront.png",
  "assets/screenshots/04-trust-center.png",
];

const FORBIDDEN_PATTERNS = [/\.env/i, /node_modules/i, /\.git/i, /agt_[a-f0-9]{16,}/i, /sk_live_/i, /sk_test_/i];

async function walk(dir, relBase = "") {
  const entries = await fs.readdir(dir, { withFileTypes: true });
  const files = [];
  for (const e of entries) {
    const abs = path.join(dir, e.name);
    const rel = relBase ? `${relBase}/${e.name}` : e.name;
    if (e.isDirectory()) {
      files.push(...(await walk(abs, rel)));
    } else if (e.isFile()) {
      files.push({ abs, rel });
    }
  }
  return files;
}

async function main() {
  for (const req of REQUIRED_FILES) {
    await fs.access(path.join(pluginDir, req));
  }

  const files = await walk(pluginDir);
  for (const f of files) {
    for (const pat of FORBIDDEN_PATTERNS.slice(0, 3)) {
      if (pat.test(f.rel)) {
        throw new Error(`Forbidden file inside plugin directory: ${f.rel}`);
      }
    }
    if (!/\.(png|jpg|jpeg|webp|ico)$/i.test(f.rel)) {
      const content = await fs.readFile(f.abs, "utf8");
      for (const pat of FORBIDDEN_PATTERNS.slice(3)) {
        if (pat.test(content)) {
          throw new Error(`Potential secret detected in ${f.rel}`);
        }
      }
    }
  }

  const mcpCfg = JSON.parse(await fs.readFile(path.join(pluginDir, ".mcp.json"), "utf8"));
  if (
    mcpCfg?.mcpServers?.["operate-center"]?.type !== "http" ||
    mcpCfg?.mcpServers?.["operate-center"]?.url !== "https://operate.center/api/mcp/openai/marketplace"
  ) {
    throw new Error("Marketplace plugin ZIP must target https://operate.center/api/mcp/openai/marketplace over HTTP MCP");
  }

  await fs.mkdir(distDir, { recursive: true });
  try {
    await fs.unlink(outZip);
  } catch {}

  const pyScript = `
import os, sys, zipfile
src_dir, out_zip = sys.argv[1], sys.argv[2]
with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
    for dirpath, _, filenames in os.walk(src_dir):
        for fn in sorted(filenames):
            full = os.path.join(dirpath, fn)
            arc = os.path.relpath(full, src_dir).replace(os.sep, "/")
            zf.write(full, arc)
with zipfile.ZipFile(out_zip, "r") as zf:
    names = sorted(zf.namelist())
    print("\\n".join(names))
`;
  const listed = execFileSync("python3", ["-c", pyScript, pluginDir, outZip], { encoding: "utf8" });
  const stat = await fs.stat(outZip);

  console.log(`Built OpenAI Marketplace Plugin ZIP: ${outZip} (${stat.size} bytes)`);
  console.log("Archive entries:\n" + listed.trim().split("\n").map((n) => `  - ${n}`).join("\n"));
}

main().catch((err) => {
  console.error("Packaging failed:", err.message || err);
  process.exit(1);
});
