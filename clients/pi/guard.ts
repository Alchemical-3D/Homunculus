/**
 * Pure Node-stdlib in-process CoreGuard for Homunculus v2 Pi extension.
 * Zero Pi runtime imports so it runs in <1ms and is 100% testable standalone.
 */
import * as fs from "node:fs";
import * as path from "node:path";

const FILE_MUTATING_TOOLS = new Set(["write", "edit"]);
const SHELL_TOOLS = new Set(["bash", "powershell", "pwsh"]);
const SHELL_MUTATION_RE =
  /(?:>>?|<<|\b(?:rm|mv|cp|chmod|chown|touch|tee|sed\s+-i|perl\s+-i|dd|truncate|mkdir|rmdir|ln|unlink|del|erase|ren|rename|remove-item|set-content|add-content|out-file|git\s+(?:checkout|reset|clean|apply|rm|mv))\b|\bfind\b[^\r\n]*(?:-delete\b|-exec(?:dir)?\b))/i;
const HARMLESS_REDIRECT_RE =
  /(?:^|(?<=[\s;|&(]))(?:[012&*]?>>?\s*(?:\/dev\/null|nul|\$null)|[012]>&[012])(?=$|[\s;|&)])/gi;
const INLINE_OR_SCRIPT_EXEC_RE =
  /\b(?:python3?(?:\.\d+)?|node|ruby|perl|pwsh|powershell|bash|sh)\s+(?:-[a-zA-Z0-9]+\s+)*(?:-[a-zA-Z]*[ce]|--eval|["']?\S+\.(?:py|js|mjs|ts|sh|ps1|rb|pl)["']?(?:\s|$))/i;

function stripHarmlessRedirects(cmd: string): string {
  return cmd.replace(HARMLESS_REDIRECT_RE, " ");
}

function safeRealpath(p: string): string {
  const abs = path.resolve(p);
  const realpathFn = fs.realpathSync.native ?? fs.realpathSync;
  try {
    return realpathFn(abs);
  } catch {
    // Walk upward to resolve symlinked ancestors (and Windows 8.3 short names) even when the leaf does not exist yet.
    const tail: string[] = [];
    let cur = abs;
    while (true) {
      const parent = path.dirname(cur);
      if (parent === cur) return abs;
      tail.unshift(path.basename(cur));
      cur = parent;
      try {
        return path.join(realpathFn(cur), ...tail);
      } catch {
        continue;
      }
    }
  }
}

function expandHomeVars(raw: string, cwd: string): string {
  const home = process.env.HOME || process.env.USERPROFILE || cwd;
  let expanded = raw.trim();
  if (expanded.startsWith("~/") || expanded === "~") {
    return path.join(home, expanded.slice(2));
  }
  expanded = expanded.replace(/^\$\{HOME\}(?=[/\\]|$)/, home);
  expanded = expanded.replace(/^\$HOME(?=[/\\]|$)/, home);
  return expanded;
}

export function isPathWithin(targetPath: string, rootDir: string, cwd: string): boolean {
  if (!targetPath || !rootDir) return false;
  const expanded = expandHomeVars(targetPath, cwd);
  let resolvedTarget = path.isAbsolute(expanded)
    ? safeRealpath(expanded)
    : safeRealpath(path.resolve(cwd, expanded));
  let resolvedRoot = safeRealpath(rootDir);
  if (process.platform === "win32") {
    resolvedTarget = resolvedTarget.toLowerCase();
    resolvedRoot = resolvedRoot.toLowerCase();
  }
  const rel = path.relative(resolvedRoot, resolvedTarget);
  return rel === "" || (!rel.startsWith("..") && !path.isAbsolute(rel));
}

function isBlessedInstallerCmd(cmd: string): boolean {
  if (/[;&|><`$()]/.test(cmd) || /\s+(?:-[a-zA-Z]*[ce]|--eval)\b/i.test(cmd)) return false;
  return /^\s*(?:(?:python3?(?:\.\d+)?|py)(?:\.exe)?|["']?\S+(?:python3?(?:\.\d+)?|py)(?:\.exe)?["']?)(?:\s+-3(?:\.\d+)?)?\s+(?:-B\s+)?["']?[^"'\s]*scripts[/\\]install\.py["']?(?:\s|$)/i.test(cmd);
}

function isInstalledSkillScriptCmd(cmd: string, installedRoot: string, cwd: string): boolean {
  if (/[;&|><`$()]/.test(cmd) || /\s+(?:-[a-zA-Z]*[ce]|--eval)\b/i.test(cmd)) return false;
  const tokens = cmd.match(/"[^"]*"|'[^']*'|\S+/g) || [];
  const normRoot = safeRealpath(installedRoot).replace(/\\/g, "/").replace(/\/+$/, "");
  let scriptIdx = -1;
  for (let i = 1; i < tokens.length; i++) {
    const cleaned = tokens[i].replace(/^["']|["']$/g, "");
    if (cleaned.startsWith("-")) continue;
    const expanded = expandHomeVars(cleaned, cwd).replace(/\\/g, "/");
    const resolved = path.isAbsolute(expanded)
      ? safeRealpath(expanded).replace(/\\/g, "/")
      : safeRealpath(path.resolve(cwd, expanded)).replace(/\\/g, "/");
    if (resolved.startsWith(`${normRoot}/skills/`) && /\/scripts\/[A-Za-z0-9_.-]+\.py$/.test(resolved)) {
      scriptIdx = i;
      break;
    }
    return false;
  }
  if (scriptIdx === -1) return false;
  // Fail-closed: reject if ANY argument (including `--flag=path`) after the script targets installedRoot.
  for (let i = scriptIdx + 1; i < tokens.length; i++) {
    const cleaned = tokens[i].replace(/^["']|["']$/g, "");
    if (!cleaned) continue;
    let val = cleaned;
    if (cleaned.startsWith("-")) {
      const eqIdx = cleaned.indexOf("=");
      if (eqIdx === -1) continue;
      val = cleaned.slice(eqIdx + 1).replace(/^["']|["']$/g, "");
    }
    if (val && (val.includes("/") || val.includes("\\") || val.startsWith("~") || val.startsWith(".") || val.startsWith("$"))) {
      if (isPathWithin(val, installedRoot, cwd)) return false;
    }
  }
  return true;
}

function extractCandidateCwds(cmd: string, baseCwd: string): string[] {
  const cwds = [baseCwd];
  const cdRe = /\bcd\s+(?:"([^"]+)"|'([^']+)'|([^\s;&|]+))/g;
  let m: RegExpExecArray | null;
  let active = baseCwd;
  while ((m = cdRe.exec(cmd)) !== null) {
    const raw = (m[1] || m[2] || m[3] || "").trim();
    if (!raw || raw === "-") continue;
    const exp = expandHomeVars(raw, active);
    active = path.isAbsolute(exp) ? safeRealpath(exp) : safeRealpath(path.resolve(active, exp));
    cwds.push(active);
  }
  return cwds;
}

function commandTargetsInstalledRoot(cmd: string, installedRoot: string, cwd: string): boolean {
  if (isPathWithin(cwd, installedRoot, cwd)) return true;
  const normRoot = safeRealpath(installedRoot).replace(/\\/g, "/");
  const normRawRoot = path.resolve(installedRoot).replace(/\\/g, "/");
  const home = (process.env.HOME || process.env.USERPROFILE || "").replace(/\\/g, "/");
  const tildeRoot = home && normRawRoot.startsWith(home) ? "~" + normRawRoot.slice(home.length) : "";
  const expandedCmd = home
    ? cmd.replace(/\$\{HOME\}/g, home).replace(/\$HOME\b/g, home).replace(/\\/g, "/")
    : cmd.replace(/\\/g, "/");
  if (
    expandedCmd.includes(normRoot) ||
    expandedCmd.includes(normRawRoot) ||
    (Boolean(tildeRoot) && expandedCmd.includes(tildeRoot))
  ) {
    return true;
  }
  const candidateCwds = extractCandidateCwds(cmd, cwd);
  const tokens = cmd.match(/"[^"]*"|'[^']*'|\S+/g) || [];
  for (const tok of tokens) {
    const cleaned = tok.replace(/^["'`()\[\]{};,&|<>]+|["'`()\[\]{};,&|<>]+$/g, "");
    if (!cleaned) continue;
    let candidate = cleaned;
    if (cleaned.startsWith("-")) {
      const eqIdx = cleaned.indexOf("=");
      if (eqIdx === -1) continue;
      candidate = cleaned.slice(eqIdx + 1).replace(/^["']|["']$/g, "");
    }
    if (!candidate) continue;
    for (const c of candidateCwds) {
      if (isPathWithin(candidate, installedRoot, c)) {
        return true;
      }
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
  const toolLow = toolName.toLowerCase();

  if (FILE_MUTATING_TOOLS.has(toolLow)) {
    const rawPath = String(input.path ?? input.file_path ?? input.target_file ?? "").trim();
    if (rawPath && isPathWithin(rawPath, installedRoot, cwd)) {
      return (
        `[HOMUNCULUS_CORE_GUARD] Direct edits to the installed Homunculus runtime (${installedRoot}) ` +
        `are blocked. Edit the Homunculus source repo and run scripts/install.py.`
      );
    }
    return null;
  }

  if (SHELL_TOOLS.has(toolLow)) {
    const cmd = String(input.command ?? input.CommandLine ?? input.cmd ?? "").trim();
    if (!cmd) return null;
    if (isBlessedInstallerCmd(cmd)) return null;
    if (isInstalledSkillScriptCmd(cmd, installedRoot, cwd)) return null;

    const sanitizedCmd = stripHarmlessRedirects(cmd);
    if (
      (SHELL_MUTATION_RE.test(sanitizedCmd) || INLINE_OR_SCRIPT_EXEC_RE.test(cmd)) &&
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
