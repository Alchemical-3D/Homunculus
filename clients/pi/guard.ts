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
  /\b(?:python3?(?:\.\d+)?|node|ruby|perl|pwsh|powershell|bash|sh)\s+(?:-[a-zA-Z0-9]+\s+)*(?:-[a-zA-Z]*[cem]|--eval|["']?\S+\.(?:py|js|mjs|ts|sh|ps1|rb|pl)["']?(?:\s|$))/i;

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

const SAFE_PY_FLAGS = new Set(["-B", "-u", "-E", "-I", "-s", "-S", "-O", "-OO"]);
const PY_LAUNCHER_VER_RE = /^-3(?:\.\d+)?(?:-(?:32|64))?$/;
const ENV_ASSIGN_RE = /^[A-Za-z_][A-Za-z0-9_]*=/;
const ALLOWED_HOMUNCULUS_MODULES = new Set(["homunculus", "homunculus.sandbox.cli_runner"]);

/**
 * Detect shell chaining, redirection, or command substitution across POSIX & Windows.
 * Only double-quoted segments treat `; & | > < ( )` as literal data (since Windows cmd.exe
 * does not quote with single quotes); `$(` and backticks stay blocked even inside `"..."`,
 * and unclosed double quotes fail closed.
 */
function hasShellMetachars(cmd: string): boolean {
  let inDouble = false;
  for (let i = 0; i < cmd.length; i++) {
    const ch = cmd[i];
    if (ch === "\r" || ch === "\n" || ch === "`") return true;
    if (inDouble) {
      if (ch === "\\" && i + 1 < cmd.length) {
        i++;
        continue;
      }
      if (ch === "\"") {
        inDouble = false;
        continue;
      }
      if (ch === "$" && cmd[i + 1] === "(") return true;
      continue;
    }
    if (ch === "\"") {
      inDouble = true;
      continue;
    }
    if (ch === ";" || ch === "&" || ch === "|" || ch === ">" || ch === "<" || ch === "(" || ch === ")") {
      return true;
    }
  }
  return inDouble;
}

function isPythonRunnerName(tok: string): boolean {
  const base = path.basename(tok.replace(/^["']|["']$/g, "").replace(/\\/g, "/")).toLowerCase().replace(/\.exe$/, "");
  return base === "python" || base === "python3" || base === "py" || /^python3\.\d+$/.test(base);
}

function isSafePyFlag(flag: string, runnerTok: string): boolean {
  if (SAFE_PY_FLAGS.has(flag)) return true;
  const base = path.basename(runnerTok.replace(/^["']|["']$/g, "").replace(/\\/g, "/")).toLowerCase();
  return (base === "py" || base === "py.exe") && PY_LAUNCHER_VER_RE.test(flag);
}

function stringMentionsRoot(text: string, installedRoot: string): boolean {
  if (!text) return false;
  const normRoot = safeRealpath(installedRoot).replace(/\\/g, "/");
  const normRawRoot = path.resolve(installedRoot).replace(/\\/g, "/");
  const home = (process.env.HOME || process.env.USERPROFILE || "").replace(/\\/g, "/");
  const tildeRoot = home && normRawRoot.startsWith(home) ? "~" + normRawRoot.slice(home.length) : "";
  const expanded = home
    ? text.replace(/\$\{HOME\}/g, home).replace(/\$HOME\b/g, home).replace(/\\/g, "/")
    : text.replace(/\\/g, "/");
  if (process.platform === "win32") {
    const low = expanded.toLowerCase();
    return (
      low.includes(normRoot.toLowerCase()) ||
      low.includes(normRawRoot.toLowerCase()) ||
      (Boolean(tildeRoot) && low.includes(tildeRoot.toLowerCase()))
    );
  }
  return (
    expanded.includes(normRoot) ||
    expanded.includes(normRawRoot) ||
    (Boolean(tildeRoot) && expanded.includes(tildeRoot))
  );
}

function argsTargetInstalledRoot(tokens: string[], startIdx: number, installedRoot: string, cwd: string): boolean {
  for (let i = startIdx; i < tokens.length; i++) {
    if (stringMentionsRoot(tokens[i], installedRoot)) return true;
    const cleaned = tokens[i].replace(/^["']|["']$/g, "");
    if (!cleaned) continue;
    let val = cleaned;
    if (cleaned.startsWith("-")) {
      const eqIdx = cleaned.indexOf("=");
      if (eqIdx === -1) continue;
      val = cleaned.slice(eqIdx + 1).replace(/^["']|["']$/g, "");
    }
    if (val && (val.includes("/") || val.includes("\\") || val.startsWith("~") || val.startsWith(".") || val.startsWith("$"))) {
      if (isPathWithin(val, installedRoot, cwd)) return true;
    }
  }
  return false;
}

function isBlessedInstallerCmd(cmd: string): boolean {
  if (hasShellMetachars(cmd) || /\s+(?:-[a-zA-Z]*[ce]|--eval)\b/i.test(cmd)) return false;
  return /^\s*(?:(?:python3?(?:\.\d+)?|py)(?:\.exe)?|["']?\S+(?:python3?(?:\.\d+)?|py)(?:\.exe)?["']?)(?:\s+-3(?:\.\d+)?)?\s+(?:-B\s+)?["']?[^"'\s]*scripts[/\\]install\.py["']?(?:\s|$)/i.test(cmd);
}

function parseSafePythonInvocation(
  cmd: string,
  installedRoot: string,
  cwd: string,
  allowModuleEnv: boolean,
): { tokens: string[]; nextIdx: number } | null {
  if (hasShellMetachars(cmd) || isPathWithin(cwd, installedRoot, cwd)) return null;
  const tokens = cmd.match(/"[^"]*"|'[^']*'|\S+/g) || [];
  let idx = 0;
  while (idx < tokens.length && ENV_ASSIGN_RE.test(tokens[idx])) {
    const eqIdx = tokens[idx].indexOf("=");
    const key = tokens[idx].slice(0, eqIdx).toUpperCase();
    const val = tokens[idx].slice(eqIdx + 1).replace(/^["']|["']$/g, "");
    const allowRootEnv = allowModuleEnv && (key === "PYTHONPATH" || key === "HOMUNCULUS_INSTALLED_ROOT");
    if (!allowRootEnv && val && (stringMentionsRoot(val, installedRoot) || isPathWithin(val, installedRoot, cwd))) {
      return null;
    }
    idx++;
  }
  if (idx + 1 >= tokens.length || !isPythonRunnerName(tokens[idx])) return null;
  const runnerTok = tokens[idx];
  idx++;
  while (idx < tokens.length && tokens[idx].startsWith("-") && !(allowModuleEnv && tokens[idx] === "-m")) {
    if (!isSafePyFlag(tokens[idx], runnerTok)) return null;
    idx++;
  }
  return idx < tokens.length ? { tokens, nextIdx: idx } : null;
}

function isInstalledSkillScriptCmd(cmd: string, installedRoot: string, cwd: string): boolean {
  const parsed = parseSafePythonInvocation(cmd, installedRoot, cwd, false);
  if (!parsed) return false;
  const { tokens, nextIdx } = parsed;
  const normRoot = safeRealpath(installedRoot).replace(/\\/g, "/").replace(/\/+$/, "");
  const cleaned = tokens[nextIdx].replace(/^["']|["']$/g, "");
  const expanded = expandHomeVars(cleaned, cwd).replace(/\\/g, "/");
  const resolved = path.isAbsolute(expanded)
    ? safeRealpath(expanded).replace(/\\/g, "/")
    : safeRealpath(path.resolve(cwd, expanded)).replace(/\\/g, "/");
  if (!resolved.startsWith(`${normRoot}/skills/`) || !/\/scripts\/[A-Za-z0-9_.-]+\.py$/.test(resolved)) {
    return false;
  }
  return !argsTargetInstalledRoot(tokens, nextIdx + 1, installedRoot, cwd);
}

function isHomunculusCliModuleCmd(cmd: string, installedRoot: string, cwd: string): boolean {
  const parsed = parseSafePythonInvocation(cmd, installedRoot, cwd, true);
  if (!parsed) return false;
  const { tokens, nextIdx } = parsed;
  if (nextIdx + 1 >= tokens.length || tokens[nextIdx] !== "-m") return false;
  const modName = tokens[nextIdx + 1].replace(/^["']|["']$/g, "");
  if (!ALLOWED_HOMUNCULUS_MODULES.has(modName)) return false;
  return !argsTargetInstalledRoot(tokens, nextIdx + 2, installedRoot, cwd);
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
  if (stringMentionsRoot(cmd, installedRoot)) return true;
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
    const sanitizedCmd = stripHarmlessRedirects(cmd);
    if (isInstalledSkillScriptCmd(sanitizedCmd, installedRoot, cwd)) return null;
    if (isHomunculusCliModuleCmd(sanitizedCmd, installedRoot, cwd)) return null;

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
