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
const SCRIPT_EXT_RE = /\.(?:py|sh|ps1|bat|cmd|js|mjs|cjs|ts|rb|pl)$/i;
const SHELL_RUNNERS = new Set(["bash", "bash.exe", "sh", "sh.exe", "pwsh", "pwsh.exe", "powershell", "powershell.exe"]);
const INLINE_SCRIPT_RUNNERS = new Set([
  "node", "node.exe", "ruby", "ruby.exe", "perl", "perl.exe", "deno", "deno.exe", "bun", "bun.exe",
]);
const PY_ARG_FLAGS = new Set(["-w", "-x", "--check-hash-based-pycs"]);
const SCRIPT_RUNNER_ARG_FLAGS = new Set(["-r", "--require", "--import", "--loader", "-i", "-c", "--conditions"]);
const WIN_DRIVE_PREFIX_RE = /^[A-Za-z]:[/\\]/;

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
      if (ch === '"') {
        inDouble = false;
        continue;
      }
      if (ch === "$" && cmd[i + 1] === "(") return true;
      continue;
    }
    if (ch === '"') {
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

function extractPathCandidates(raw: string): string[] {
  const candidates = new Set<string>();
  const add = (val: string): void => {
    const v = val.trim();
    if (!v) return;
    candidates.add(v);
    if (v.endsWith("\\") && !(v.length === 3 && WIN_DRIVE_PREFIX_RE.test(v))) {
      const trimmed = v.replace(/\\+$/, "");
      if (trimmed) candidates.add(trimmed);
    }
    if (/^file:\/\//i.test(v)) {
      let urlPath = v.replace(/^file:\/\//i, "");
      if (urlPath.length >= 4 && urlPath[0] === "/" && WIN_DRIVE_PREFIX_RE.test(urlPath.slice(1))) {
        urlPath = urlPath.slice(1);
      }
      add(urlPath);
    } else if (v.includes(":") && !WIN_DRIVE_PREFIX_RE.test(v)) {
      for (const piece of v.split(":")) {
        if (piece && piece !== v) add(piece);
      }
    }
  };
  const cleaned = raw.replace(/^["'`()\[\]{};,&|<>]+|["'`()\[\]{};,&|<>]+$/g, "").trim();
  if (cleaned) add(cleaned);
  for (const seg of raw.split(/['"`()[\]{},;=<>|&]+/)) {
    const trimmed = seg.trim();
    if (!trimmed) continue;
    add(trimmed);
    for (const sub of trimmed.split(/\s+/)) {
      if (sub) add(sub);
    }
  }
  return Array.from(candidates);
}

function tokenReferencesEnvVars(raw: string, envVars: ReadonlySet<string>): boolean {
  for (const name of envVars) {
    const escaped = name.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    if (new RegExp(`(?:\\$\\{?(?:env:)?|%|['"]|os\\.environ\\s*\\[\\s*['"]|getenv\\s*\\(\\s*['"])${escaped}(?:\\}|%|\\b|['"])`, "i").test(raw)) {
      return true;
    }
  }
  return false;
}

function argsTargetInstalledRoot(
  tokens: string[],
  startIdx: number,
  installedRoot: string,
  cwd: string,
  rootEnvVars: ReadonlySet<string> = new Set(),
): boolean {
  const bareCanHit = isPathWithin(installedRoot, cwd, cwd);
  for (let i = startIdx; i < tokens.length; i++) {
    const raw = tokens[i];
    if (stringMentionsRoot(raw, installedRoot) || tokenReferencesEnvVars(raw, rootEnvVars)) return true;
    for (const val of extractPathCandidates(raw)) {
      if (!val || val.startsWith("-")) continue;
      if (val.includes("/") || val.includes("\\") || val.startsWith("~") || val.startsWith(".") || val.startsWith("$") || bareCanHit) {
        if (isPathWithin(val, installedRoot, cwd)) return true;
      }
    }
  }
  return false;
}

function tokenizeShell(cmd: string): string[] {
  return cmd.match(/(?:[^\s"']|"[^"]*"|'[^']*')+|"[^"]*|'[^']*/g) || [];
}

function isUnverifiedScriptOrInlineExec(cmd: string): boolean {
  for (const rawSeg of cmd.split(/[;&|\r\n]+/)) {
    const seg = rawSeg.trim();
    if (!seg) continue;
    const tokens = tokenizeShell(seg);
    let idx = 0;
    while (idx < tokens.length && (tokens[idx] === "env" || ENV_ASSIGN_RE.test(tokens[idx]))) {
      idx++;
    }
    if (idx >= tokens.length) continue;
    const firstName = path.basename(tokens[idx].replace(/^["']|["']$/g, "").replace(/\\/g, "/")).toLowerCase();
    if (SCRIPT_EXT_RE.test(firstName)) return true;
    if (firstName === "cmd" || firstName === "cmd.exe") {
      if (tokens.slice(idx + 1).some((t) => { const low = t.toLowerCase(); return low === "/c" || low === "/k"; })) return true;
      continue;
    }
    const isPy = isPythonRunnerName(firstName);
    const isSh = SHELL_RUNNERS.has(firstName);
    const isScriptRunner = INLINE_SCRIPT_RUNNERS.has(firstName);
    if (!isPy && !isSh && !isScriptRunner) continue;
    const isPs = firstName === "pwsh" || firstName === "pwsh.exe" || firstName === "powershell" || firstName === "powershell.exe";
    idx++;
    while (idx < tokens.length) {
      const tok = tokens[idx].replace(/^["']|["']$/g, "");
      const low = tok.toLowerCase();
      if (low === "-c" || low === "-" || low === "-command" || low === "-encodedcommand" || low === "-enc") return true;
      if (isPy) {
        if (PY_ARG_FLAGS.has(low)) {
          idx += 2;
          continue;
        }
        if (low.startsWith("-") && !low.startsWith("--") && !low.startsWith("-w") && !low.startsWith("-x") && (low.slice(1).includes("c") || low.slice(1).includes("m"))) {
          return true;
        }
      } else if (isScriptRunner) {
        if (SCRIPT_RUNNER_ARG_FLAGS.has(low)) {
          idx += 2;
          continue;
        }
        if (low === "-e" || low === "--eval" || low === "-p" || low === "--print" || (
          low.startsWith("-") && !low.startsWith("--") && !low.startsWith("-r") && !low.startsWith("-i") && !low.startsWith("-c") && (low.slice(1).includes("e") || low.slice(1).includes("p"))
        )) {
          return true;
        }
      } else if (isSh) {
        if (isPs && (low === "-executionpolicy" || low === "-ep")) {
          idx += 2;
          continue;
        }
        if (!isPs) {
          if (low === "-o" || low === "+o") {
            idx += 2;
            continue;
          }
          if (low.startsWith("-") && !low.startsWith("--") && low.slice(1).includes("c")) return true;
        }
      }
      if (tok.startsWith("-") || (!isPs && isSh && tok.startsWith("+"))) {
        idx++;
        continue;
      }
      if (SCRIPT_EXT_RE.test(path.basename(tok.replace(/\\/g, "/")))) return true;
      break;
    }
  }
  return false;
}

function isVerifiedInstallerPath(scriptTok: string, installedRoot: string, cwd: string): boolean {
  const cleaned = scriptTok.replace(/^["']|["']$/g, "");
  const expanded = expandHomeVars(cleaned, cwd);
  const abs = path.isAbsolute(expanded) ? safeRealpath(expanded) : safeRealpath(path.resolve(cwd, expanded));
  try {
    if (!fs.statSync(abs).isFile()) return false;
  } catch {
    return false;
  }
  if (isPathWithin(abs, installedRoot, cwd)) return false;
  const repoRoot = path.dirname(path.dirname(abs));
  return (
    fs.existsSync(path.join(repoRoot, "homunculus", "__init__.py")) &&
    fs.existsSync(path.join(repoRoot, "plugin", "plugin.json"))
  );
}

function isBlessedInstallerCmd(cmd: string, installedRoot: string, cwd: string): boolean {
  if (hasShellMetachars(cmd) || /\s+(?:-[a-zA-Z]*[ce]|--eval)\b/i.test(cmd)) return false;
  const m = cmd.match(
    /^\s*(?:(?:python3?(?:\.\d+)?|py)(?:\.exe)?|["']?\S+(?:python3?(?:\.\d+)?|py)(?:\.exe)?["']?)(?:\s+-3(?:\.\d+)?)?\s+(?:-B\s+)?(["']?[^"'\s]*scripts[/\\]install\.py["']?)(?:\s|$)/i,
  );
  if (!m) return false;
  return isVerifiedInstallerPath(m[1], installedRoot, cwd);
}

function parseSafePythonInvocation(
  cmd: string,
  installedRoot: string,
  cwd: string,
  allowModuleEnv: boolean,
): { tokens: string[]; nextIdx: number; rootEnvVars: Set<string> } | null {
  if (hasShellMetachars(cmd) || isPathWithin(cwd, installedRoot, cwd)) return null;
  const tokens = tokenizeShell(cmd);
  let idx = 0;
  const rootEnvVars = new Set<string>();
  while (idx < tokens.length && ENV_ASSIGN_RE.test(tokens[idx])) {
    const eqIdx = tokens[idx].indexOf("=");
    const key = tokens[idx].slice(0, eqIdx).toUpperCase();
    const val = tokens[idx].slice(eqIdx + 1).replace(/^["']|["']$/g, "");
    const allowRootEnv = allowModuleEnv && (key === "PYTHONPATH" || key === "HOMUNCULUS_INSTALLED_ROOT");
    const targetsRoot = Boolean(val) && (
      stringMentionsRoot(val, installedRoot) ||
      extractPathCandidates(val).some((c) => Boolean(c) && isPathWithin(c, installedRoot, cwd))
    );
    if (targetsRoot) {
      if (!allowRootEnv) return null;
      rootEnvVars.add(key);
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
  return idx < tokens.length ? { tokens, nextIdx: idx, rootEnvVars } : null;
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
  const { tokens, nextIdx, rootEnvVars } = parsed;
  if (nextIdx + 1 >= tokens.length || tokens[nextIdx] !== "-m") return false;
  const modName = tokens[nextIdx + 1].replace(/^["']|["']$/g, "");
  if (!ALLOWED_HOMUNCULUS_MODULES.has(modName)) return false;
  return !argsTargetInstalledRoot(tokens, nextIdx + 2, installedRoot, cwd, rootEnvVars);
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
  const checkCandidate = (candidate: string): boolean => {
    if (!candidate || candidate.startsWith("-")) return false;
    for (const c of candidateCwds) {
      if (isPathWithin(candidate, installedRoot, c)) return true;
    }
    return false;
  };
  for (const candidate of extractPathCandidates(cmd)) {
    if (checkCandidate(candidate)) return true;
  }
  const tokens = tokenizeShell(cmd);
  for (const tok of tokens) {
    for (const candidate of extractPathCandidates(tok)) {
      if (checkCandidate(candidate)) return true;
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
    if (isBlessedInstallerCmd(cmd, installedRoot, cwd)) return null;
    const sanitizedCmd = stripHarmlessRedirects(cmd);
    if (isInstalledSkillScriptCmd(sanitizedCmd, installedRoot, cwd)) return null;
    if (isHomunculusCliModuleCmd(sanitizedCmd, installedRoot, cwd)) return null;

    if (
      (SHELL_MUTATION_RE.test(sanitizedCmd) || isUnverifiedScriptOrInlineExec(cmd)) &&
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
