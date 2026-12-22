/**
 * Pure Node-stdlib in-process CoreGuard for Homunculus v2 Pi extension.
 * Zero Pi runtime imports so it runs in <1ms and is 100% testable standalone.
 */
import * as fs from "node:fs";
import * as path from "node:path";

const FILE_MUTATING_TOOLS = new Set(["write", "edit"]);
const SHELL_TOOLS = new Set(["bash", "powershell"]);
const SHELL_MUTATION_RE =
  /(?:>>?|<<|\b(?:rm|mv|cp|chmod|chown|touch|tee|sed\s+-i|perl\s+-i|dd|truncate|mkdir|rmdir|ln|unlink|git\s+(?:checkout|reset|clean|apply|rm))\b)/i;
const INLINE_OR_SCRIPT_EXEC_RE =
  /\b(?:python3?(?:\.\d+)?|node|ruby|perl|pwsh|powershell|bash|sh)\s+(?:-[a-zA-Z]*[ce]|--eval|\S+\.(?:py|js|mjs|ts|sh|ps1|rb|pl)\b)/i;

function safeRealpath(p: string): string {
  try {
    return fs.realpathSync(p);
  } catch {
    return path.resolve(p);
  }
}

export function isPathWithin(targetPath: string, rootDir: string, cwd: string): boolean {
  if (!targetPath || !rootDir) return false;
  let expanded = targetPath.trim();
  if (expanded.startsWith("~/") || expanded === "~") {
    const home = process.env.HOME || process.env.USERPROFILE || cwd;
    expanded = path.join(home, expanded.slice(2));
  }
  const resolvedTarget = path.isAbsolute(expanded)
    ? safeRealpath(expanded)
    : safeRealpath(path.resolve(cwd, expanded));
  const resolvedRoot = safeRealpath(rootDir);
  const rel = path.relative(resolvedRoot, resolvedTarget);
  return rel === "" || (!rel.startsWith("..") && !path.isAbsolute(rel));
}

function isBlessedInstallerCmd(cmd: string): boolean {
  if (/[;&|><`$()]/.test(cmd) || /\s+(?:-[a-zA-Z]*[ce]|--eval)\b/i.test(cmd)) return false;
  return /^\s*(?:python3?(?:\.\d+)?|\S+python3?(?:\.\d+)?)\s+(?:-B\s+)?["']?[^"'\s]*scripts[/\\]install\.py["']?(?:\s|$)/.test(cmd);
}

function isInstalledSkillScriptCmd(cmd: string, installedRoot: string, cwd: string): boolean {
  if (/[;&|><`$()]/.test(cmd) || /\s+(?:-[a-zA-Z]*[ce]|--eval)\b/i.test(cmd)) return false;
  const tokens = cmd.match(/"[^"]*"|'[^']*'|\S+/g) || [];
  const normRoot = safeRealpath(installedRoot).replace(/\\/g, "/").replace(/\/+$/, "");
  let scriptIdx = -1;
  for (let i = 1; i < tokens.length; i++) {
    const cleaned = tokens[i].replace(/^["']|["']$/g, "").replace(/\\/g, "/");
    if (cleaned.startsWith("-")) continue;
    const resolved = path.isAbsolute(cleaned) ? safeRealpath(cleaned).replace(/\\/g, "/") : safeRealpath(path.resolve(cwd, cleaned)).replace(/\\/g, "/");
    if (resolved.startsWith(`${normRoot}/skills/`) && /\/scripts\/[A-Za-z0-9_.-]+\.py$/.test(resolved)) {
      scriptIdx = i;
      break;
    }
    return false;
  }
  if (scriptIdx === -1) return false;
  // Fail-closed: reject if ANY argument after the script path targets installedRoot
  for (let i = scriptIdx + 1; i < tokens.length; i++) {
    const cleaned = tokens[i].replace(/^["']|["']$/g, "");
    if (!cleaned || cleaned.startsWith("-")) continue;
    const val = cleaned.includes("=") ? cleaned.split("=", 2)[1] : cleaned;
    if (val && (val.includes("/") || val.includes("\\") || val.startsWith("~") || val.startsWith("."))) {
      if (isPathWithin(val, installedRoot, cwd)) return false;
    }
  }
  return true;
}

function commandTargetsInstalledRoot(cmd: string, installedRoot: string, cwd: string): boolean {
  if (isPathWithin(cwd, installedRoot, cwd)) return true;
  const normRoot = safeRealpath(installedRoot).replace(/\\/g, "/");
  const normRawRoot = path.resolve(installedRoot).replace(/\\/g, "/");
  const home = (process.env.HOME || process.env.USERPROFILE || "").replace(/\\/g, "/");
  const tildeRoot = home && normRawRoot.startsWith(home) ? "~" + normRawRoot.slice(home.length) : "";
  const normCmd = cmd.replace(/\\/g, "/");
  if (
    normCmd.includes(normRoot) ||
    normCmd.includes(normRawRoot) ||
    (Boolean(tildeRoot) && normCmd.includes(tildeRoot))
  ) {
    return true;
  }
  // Check relative path tokens resolved against cwd (e.g. `rm -rf homunculus` from `~/.pi/agent`)
  const tokens = cmd.match(/"[^"]*"|'[^']*'|\S+/g) || [];
  for (const tok of tokens) {
    const cleaned = tok.replace(/^["'`()\[\]{};,&|<>]+|["'`()\[\]{};,&|<>]+$/g, "");
    if (!cleaned || cleaned.startsWith("-")) continue;
    const candidate = cleaned.includes("=") ? cleaned.split("=", 2)[1] : cleaned;
    if (candidate && isPathWithin(candidate, installedRoot, cwd)) {
      return true;
    }
  }
  return false;
}

export function evaluateCoreGuard(
  toolName: string,
  input: Record<string, unknown>,
  installedRoot: string,
  devMode: boolean,
  cwd: string,
): string | null {
  if (devMode || !installedRoot) return null;

  if (FILE_MUTATING_TOOLS.has(toolName)) {
    const rawPath = String(input.path ?? input.file_path ?? input.target_file ?? "").trim();
    if (rawPath && isPathWithin(rawPath, installedRoot, cwd)) {
      return (
        `[HOMUNCULUS_CORE_GUARD] Direct edits to the installed Homunculus runtime (${installedRoot}) ` +
        `are blocked. Edit the Homunculus source repo and run scripts/install.py.`
      );
    }
    return null;
  }

  if (SHELL_TOOLS.has(toolName)) {
    const cmd = String(input.command ?? input.CommandLine ?? "").trim();
    if (!cmd) return null;
    if (isBlessedInstallerCmd(cmd)) return null;
    if (isInstalledSkillScriptCmd(cmd, installedRoot, cwd)) return null;

    if (
      (SHELL_MUTATION_RE.test(cmd) || INLINE_OR_SCRIPT_EXEC_RE.test(cmd)) &&
      commandTargetsInstalledRoot(cmd, installedRoot, cwd)
    ) {
      return (
        `[HOMUNCULUS_CORE_GUARD] Ad-hoc shell mutation targeting the installed Homunculus runtime ` +
        `(${installedRoot}) is blocked. Use scripts/install.py for installs/upgrades.`
      );
    }
  }

  return null;
}
