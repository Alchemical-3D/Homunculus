/**
 * Optional Native Pi Memory Pack integration (`clients/pi/memory.ts`).
 *
 * Loaded ONLY when `"memory"` is present in `runtime-config.json` `packs`.
 * Zero external npm dependencies (pure Node stdlib + Pi host peer deps).
 *
 * Provides:
 * - `homunculus_memory` tool (exact 6 actions: kickstart, recall, remember, update, handoff, distill)
 * - Collapsed TUI result badges
 * - Slash commands: `/kickstart`, `/remember`, `/handoff`, `/distill`, `/memory`
 * - Non-destructive `session_before_compact` + `session_compact` anchor injection
 * - Fast async `Nomic` / `FTS5` footer backend probe
 */
import { execFile } from "node:child_process";
import * as fs from "node:fs";
import * as path from "node:path";
import type { ExtensionAPI, ExtensionContext, ToolDefinition } from "@earendil-works/pi-coding-agent";
import { Text } from "@earendil-works/pi-tui";
import { Type } from "typebox";
import type { HomunculusSessionStats, HomunculusTelemetry, HomunculusWorker } from "./worker.ts";

const DEFAULT_EMBED_URL = "http://127.0.0.1:8085/v1/embeddings";
const DEFAULT_EMBED_MODEL = "text-embedding-nomic-embed-text-v1.5";

function resolvePath(raw: string, cwd: string): string {
  const trimmed = raw.trim();
  if (!trimmed) return cwd;
  if (trimmed.startsWith("~/") || trimmed === "~") {
    const home = process.env.HOME || process.env.USERPROFILE || cwd;
    return path.resolve(home, trimmed.slice(2));
  }
  return path.isAbsolute(trimmed) ? path.resolve(trimmed) : path.resolve(cwd, trimmed);
}

function asTextComp(lastComp: unknown): Text {
  return lastComp instanceof Text ? lastComp : new Text("", 0, 0);
}

function discoverHomunculusJson(startDir: string): { data: Record<string, unknown>; dir: string } | null {
  const envCfg = (process.env.HOMUNCULUS_CONFIG || "").trim();
  if (envCfg) {
    try {
      const p = path.resolve(envCfg);
      if (fs.existsSync(p)) {
        const parsed = JSON.parse(fs.readFileSync(p, "utf-8"));
        if (parsed && typeof parsed === "object") {
          return { data: parsed as Record<string, unknown>, dir: path.dirname(p) };
        }
      }
    } catch {
      // Fall through to upward walk
    }
  }
  let cur = path.resolve(startDir);
  for (let i = 0; i < 16; i++) {
    const cand = path.join(cur, ".homunculus.json");
    try {
      if (fs.existsSync(cand)) {
        const parsed = JSON.parse(fs.readFileSync(cand, "utf-8"));
        if (parsed && typeof parsed === "object") {
          return { data: parsed as Record<string, unknown>, dir: cur };
        }
      }
    } catch {
      return null;
    }
    const parent = path.dirname(cur);
    if (parent === cur) break;
    cur = parent;
  }
  return null;
}

function resolveConfiguredVaultRoot(cwd: string, boundMemoryRoot?: string): string | null {
  const envRoot = (process.env.HOMUNCULUS_MEMORY_ROOT || "").trim();
  if (envRoot) return resolvePath(envRoot, cwd);
  if (boundMemoryRoot && boundMemoryRoot.trim()) return resolvePath(boundMemoryRoot.trim(), cwd);
  const cfg = discoverHomunculusJson(cwd);
  if (!cfg) return null;
  const mem = cfg.data.memory as Record<string, unknown> | undefined;
  const raw = (mem && typeof mem.root === "string" && mem.root.trim())
    ? mem.root.trim()
    : (typeof cfg.data.memory_root === "string" ? cfg.data.memory_root.trim() : "");
  if (!raw) return null;
  return resolvePath(raw, cfg.dir);
}

function matchProjectByRepoPath(cwd: string, boundMemoryRoot?: string): string | null {
  const vaultRoot = resolveConfiguredVaultRoot(cwd, boundMemoryRoot);
  if (!vaultRoot) return null;
  const projectsDir = path.join(vaultRoot, "projects");
  try {
    if (!fs.existsSync(projectsDir) || fs.lstatSync(projectsDir).isSymbolicLink()) return null;
    const normCwd = path.resolve(cwd);
    for (const entry of fs.readdirSync(projectsDir, { withFileTypes: true })) {
      if (!entry.isDirectory() || entry.isSymbolicLink()) continue;
      const metaPath = path.join(projectsDir, entry.name, "_project.md");
      if (!fs.existsSync(metaPath) || fs.lstatSync(metaPath).isSymbolicLink()) continue;
      const raw = fs.readFileSync(metaPath, "utf-8");
      const m = raw.match(/^repo_path:\s*(.+)$/m);
      if (!m) continue;
      let rp = m[1].trim();
      if ((rp.startsWith('"') && rp.endsWith('"')) || (rp.startsWith("'") && rp.endsWith("'"))) {
        try { rp = JSON.parse(rp); } catch { rp = rp.slice(1, -1); }
      }
      if (!rp) continue;
      const resolvedRepo = path.resolve(rp);
      if (normCwd === resolvedRepo || normCwd.startsWith(resolvedRepo + path.sep)) {
        return entry.name;
      }
    }
  } catch {
    return null;
  }
  return null;
}

const SAFE_PROJECT_KEY_RE = /^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$/;

function isSafeNonSymlinkProjectDir(vaultRoot: string, project: string): boolean {
  try {
    const pDir = path.join(vaultRoot, "projects", project);
    if (!fs.existsSync(pDir)) return true;
    const st = fs.lstatSync(pDir);
    if (st.isSymbolicLink() || !st.isDirectory()) return false;
    const meta = path.join(pDir, "_project.md");
    if (fs.existsSync(meta) && fs.lstatSync(meta).isSymbolicLink()) return false;
    return true;
  } catch {
    return false;
  }
}

export function resolveKickstartPreflight(
  cwd: string,
  requestedProject: string | undefined,
  boundMemoryRoot?: string,
  explicitMemoryRoot?: string,
): { kind: "forward"; project: string } | { kind: "uninitialized"; payload: Record<string, unknown> } {
  const vaultRoot = explicitMemoryRoot
    ? resolvePath(explicitMemoryRoot, cwd)
    : resolveConfiguredVaultRoot(cwd, boundMemoryRoot);
  const raw = (requestedProject || "").trim();

  // Fail-closed: symlink vault root MUST go to Python worker for strict rejection.
  if (vaultRoot) {
    try {
      if (fs.existsSync(vaultRoot) && fs.lstatSync(vaultRoot).isSymbolicLink()) {
        return { kind: "forward", project: raw };
      }
    } catch {
      return { kind: "forward", project: raw };
    }
  }

  const matched = matchProjectByRepoPath(cwd, vaultRoot || boundMemoryRoot);

  if (!raw) {
    if (matched) return { kind: "forward", project: matched };
    return {
      kind: "uninitialized",
      payload: {
        status: "uninitialized",
        project: null,
        pinned_count: 0,
        unpinned_active_count: 0,
        message: "No Homunculus project initialized for this repository; proceed normally without retrying kickstart.",
      },
    };
  }

  // Fail-closed: invalid chars, traversal, 'global', or symlinks MUST go to Python worker for strict rejection.
  if (raw === "global" || !SAFE_PROJECT_KEY_RE.test(raw)) {
    return { kind: "forward", project: raw };
  }
  if (!vaultRoot) {
    return {
      kind: "uninitialized",
      payload: {
        status: "uninitialized",
        project: raw,
        pinned_count: 0,
        unpinned_active_count: 0,
        message: "No Homunculus vault configured; proceed normally without retrying kickstart.",
      },
    };
  }
  if (!isSafeNonSymlinkProjectDir(vaultRoot, raw)) {
    return { kind: "forward", project: raw };
  }
  if (projectExistsInVault(vaultRoot, raw)) {
    return { kind: "forward", project: raw };
  }
  if (matched && matched !== raw) {
    return {
      kind: "uninitialized",
      payload: {
        status: "uninitialized",
        project: raw,
        matched_repo_project: matched,
        pinned_count: 0,
        unpinned_active_count: 0,
        message: `Project '${raw}' is not initialized, but this repository matches '${matched}'. Call kickstart with project='${matched}'.`,
      },
    };
  }
  return {
    kind: "uninitialized",
    payload: {
      status: "uninitialized",
      project: raw,
      pinned_count: 0,
      unpinned_active_count: 0,
      message: `Project '${raw}' is not initialized in vault; proceed normally without retrying kickstart.`,
    },
  };
}

function projectExistsInVault(vaultRoot: string | null, project: string): boolean {
  if (!vaultRoot || !project) return false;
  try {
    const meta = path.join(vaultRoot, "projects", project, "_project.md");
    return fs.existsSync(meta) && !fs.lstatSync(meta).isSymbolicLink();
  } catch {
    return false;
  }
}

export function inferActiveProject(cwd: string, boundMemoryRoot?: string): string {
  const vaultRoot = resolveConfiguredVaultRoot(cwd, boundMemoryRoot);
  const matched = matchProjectByRepoPath(cwd, boundMemoryRoot);
  if (matched) return matched;
  const base = path.basename(path.resolve(cwd)).replace(/[^A-Za-z0-9._-]+/g, "-").replace(/^-+|-+$/g, "");
  if (base && projectExistsInVault(vaultRoot, base)) return base;
  const cfg = discoverHomunculusJson(cwd);
  if (cfg) {
    const mem = cfg.data.memory as Record<string, unknown> | undefined;
    const cfgProj = (mem && typeof mem.project === "string" && mem.project.trim())
      ? mem.project.trim()
      : (typeof cfg.data.project === "string" ? cfg.data.project.trim() : "");
    if (cfgProj && (!vaultRoot || projectExistsInVault(vaultRoot, cfgProj))) {
      return cfgProj;
    }
  }
  return "global";
}

export function hasConfiguredVault(cwd: string, boundMemoryRoot?: string): boolean {
  return resolveConfiguredVaultRoot(cwd, boundMemoryRoot) !== null;
}

function resolveEmbedEndpoint(cwd: string): { enabled: boolean; url: string; model: string } {
  const cfg = discoverHomunculusJson(cwd);
  const mem = (cfg?.data.memory && typeof cfg.data.memory === "object")
    ? (cfg.data.memory as Record<string, unknown>)
    : {};
  const emb = (mem.embeddings && typeof mem.embeddings === "object")
    ? (mem.embeddings as Record<string, unknown>)
    : {};

  let enabled = typeof emb.enabled === "boolean" ? emb.enabled : true;
  let url = typeof emb.base_url === "string" && emb.base_url.trim() ? emb.base_url.trim() : DEFAULT_EMBED_URL;
  let model = typeof emb.model === "string" && emb.model.trim() ? emb.model.trim() : DEFAULT_EMBED_MODEL;

  const envEnabled = process.env.HOMUNCULUS_EMBED_ENABLED;
  if (envEnabled !== undefined) {
    const low = envEnabled.trim().toLowerCase();
    if (["0", "false", "no", "off"].includes(low)) enabled = false;
    else if (["1", "true", "yes", "on"].includes(low)) enabled = true;
  }
  if ((process.env.HOMUNCULUS_EMBED_URL || "").trim()) url = process.env.HOMUNCULUS_EMBED_URL!.trim();
  if ((process.env.HOMUNCULUS_EMBED_MODEL || "").trim()) model = process.env.HOMUNCULUS_EMBED_MODEL!.trim();
  return { enabled, url, model };
}

export async function probeEmbedBackend(cwd: string): Promise<"Nomic" | "FTS5"> {
  const { enabled, url, model } = resolveEmbedEndpoint(cwd);
  if (!enabled) return "FTS5";
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 1200);
  try {
    const resp = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json" },
      body: JSON.stringify({ model, input: ["search_query: ping"] }),
      signal: controller.signal,
    });
    if (!resp.ok) return "FTS5";
    const parsed = (await resp.json()) as { data?: Array<{ embedding?: unknown }> };
    const first = Array.isArray(parsed?.data) ? parsed.data[0] : null;
    if (first && Array.isArray(first.embedding) && first.embedding.length > 0) {
      return "Nomic";
    }
    return "FTS5";
  } catch {
    return "FTS5";
  } finally {
    clearTimeout(timer);
  }
}

export function formatMemoryBadge(
  action: string,
  data: Record<string, unknown> | null,
  isError: boolean,
): string {
  if (!data) return isError ? `memory(${action}) · error` : `memory(${action}) · done`;
  const status = typeof data.status === "string" ? data.status : (isError ? "error" : "ok");
  if (action === "kickstart") {
    const proj = typeof data.project === "string" ? data.project : "";
    const pinned = typeof data.pinned_count === "number" ? data.pinned_count : 0;
    const drift = (data.git_drift && typeof data.git_drift === "object")
      ? (data.git_drift as Record<string, unknown>)
      : null;
    const commits = Array.isArray(drift?.commits_since_handoff) ? drift.commits_since_handoff.length : 0;
    const driftTxt = commits > 0 ? `${commits} drift commits` : (drift?.drift_detected ? "dirty tree" : "clean");
    return `memory(kickstart:${proj}) · ${pinned} pinned · ${driftTxt}`;
  }
  if (action === "recall") {
    const count = typeof data.count === "number" ? data.count : 0;
    const mode = typeof data.search_mode === "string" ? data.search_mode : "fts5";
    return `memory(recall) · ${count} hits (${mode})`;
  }
  if (action === "remember") {
    const sim = Array.isArray(data.similar_memories) ? data.similar_memories : [];
    if (status === "conflict_blocked" || status === "conflict_preview") {
      const top = sim[0] && typeof sim[0] === "object" ? (sim[0] as Record<string, unknown>) : null;
      const score = typeof top?.similarity === "number" ? ` (${top.similarity})` : "";
      return `memory(remember) · ${status}${score}`;
    }
    if (status === "dry_run_ok") {
      return `memory(remember:dry_run) · ${sim.length} similar`;
    }
    const id = typeof data.id === "string" ? data.id : status;
    return `memory(remember) · ${id}`;
  }
  if (action === "update") {
    const id = typeof data.id === "string" ? data.id : "note";
    const st = typeof data.note_status === "string" ? data.note_status : status;
    return `memory(update) · ${id} (${st})`;
  }
  if (action === "handoff") {
    const proj = typeof data.project === "string" ? data.project : "";
    if (status === "dry_run_ok") {
      return `memory(handoff:dry_run:${proj})`;
    }
    const sha = typeof data.head_sha === "string" && data.head_sha ? `HEAD ${data.head_sha.slice(0, 7)}` : "saved";
    return `memory(handoff:${proj}) · ${sha}`;
  }
  if (action === "distill") {
    const warns = Array.isArray(data.warnings) ? data.warnings.length : 0;
    const conflicts = Array.isArray(data.section_conflicts) ? data.section_conflicts.length : 0;
    if (status === "already_distilled") {
      return "memory(distill) · already_distilled";
    }
    if (status === "dry_run_ok") {
      return `memory(distill:dry_run) · ${warns} warn · ${conflicts} conflict`;
    }
    const id = typeof data.id === "string" ? data.id : status;
    return `memory(distill) · ${id}`;
  }
  return `memory(${action}) · ${status}`;
}

export function buildCompactionAnchor(kickstartData: Record<string, unknown>): string {
  const project = String(kickstartData.project || "unknown");
  const entity = String(kickstartData.entity || "unknown");
  const lines: string[] = [
    `[HOMUNCULUS MEMORY ANCHOR — ${project} (entity: ${entity})]`,
  ];

  const pinned = Array.isArray(kickstartData.pinned_invariants)
    ? (kickstartData.pinned_invariants as Array<Record<string, unknown>>)
    : [];
  if (pinned.length > 0) {
    lines.push("Pinned Invariants:");
    for (const item of pinned.slice(0, 8)) {
      const id = String(item.id || "");
      const title = String(item.title || "");
      const body = String(item.body || "").replace(/\s+/g, " ").trim().slice(0, 180);
      lines.push(`- ${id} [${String(item.type || "invariant")}] ${title}${body ? ` — ${body}` : ""}`);
    }
  } else {
    lines.push("Pinned Invariants: (none)");
  }

  const ho = (kickstartData.latest_handoff && typeof kickstartData.latest_handoff === "object")
    ? (kickstartData.latest_handoff as Record<string, unknown>)
    : null;
  if (ho) {
    const sha = typeof ho.head_sha === "string" && ho.head_sha ? ` · HEAD ${ho.head_sha}` : "";
    lines.push(`Latest Handoff: ${String(ho.title || ho.rel_path || "checkpoint")} (${String(ho.created || "")}${sha})`);
  }

  const drift = (kickstartData.git_drift && typeof kickstartData.git_drift === "object")
    ? (kickstartData.git_drift as Record<string, unknown>)
    : null;
  if (drift && drift.drift_detected) {
    const commits = Array.isArray(drift.commits_since_handoff) ? drift.commits_since_handoff.length : 0;
    const dirty = typeof drift.dirty_count === "number" ? drift.dirty_count : 0;
    lines.push(`Git Drift: ${commits} commit(s) since handoff, ${dirty} dirty file(s).`);
  }

  lines.push(
    "Reflect Reminder (non-destructive): If 1-3 high-surprisal lessons emerged before compaction, " +
    "preview them with `homunculus_memory(action=\"remember\", ..., dry_run=true)` or run `/handoff` " +
    "to confirm before writing.",
  );
  return lines.join("\n");
}

function runMemoryAdminCli(
  worker: HomunculusWorker,
  subArgs: string[],
  cwd: string,
): Promise<{ code: number; stdout: string; stderr: string }> {
  const pyPathRoot = fs.existsSync(path.join(worker.config.installedRoot, "homunculus", "__init__.py"))
    ? worker.config.installedRoot
    : worker.config.repoRoot;
  const existingPyPath = process.env.PYTHONPATH || "";
  const env: NodeJS.ProcessEnv = {
    ...process.env,
    PYTHONUTF8: "1",
    PYTHONIOENCODING: "utf-8",
    PYTHONPATH: existingPyPath ? `${pyPathRoot}${path.delimiter}${existingPyPath}` : pyPathRoot,
    HOMUNCULUS_INSTALLED_ROOT: worker.config.installedRoot,
  };
  if (worker.config.memoryRoot && worker.config.packs.includes("memory") && !env.HOMUNCULUS_MEMORY_ROOT) {
    env.HOMUNCULUS_MEMORY_ROOT = worker.config.memoryRoot;
  }
  return new Promise((resolve) => {
    execFile(
      worker.config.pythonBin,
      ["-B", "-m", "homunculus", "memory", ...subArgs],
      { cwd, env, timeout: 15_000, windowsHide: true },
      (err, stdout, stderr) => {
        const code = err && typeof (err as { code?: unknown }).code === "number"
          ? ((err as { code: number }).code)
          : (err ? 1 : 0);
        resolve({ code, stdout: String(stdout || ""), stderr: String(stderr || "") });
      },
    );
  });
}

const memorySchema = Type.Object({
  action: Type.String({ enum: ["kickstart", "recall", "remember", "update", "handoff", "distill"] }),
  project: Type.Optional(Type.String()),
  repo_path: Type.Optional(Type.String()),
  query: Type.Optional(Type.String()),
  entity: Type.Optional(Type.String()),
  file_path: Type.Optional(Type.String()),
  include_archived: Type.Optional(Type.Boolean()),
  include_references: Type.Optional(Type.Boolean()),
  limit: Type.Optional(Type.Number()),
  char_budget: Type.Optional(Type.Number()),
  title: Type.Optional(Type.String()),
  body: Type.Optional(Type.String()),
  type: Type.Optional(Type.String({ enum: ["trap", "decision", "invariant", "pattern"] })),
  status: Type.Optional(Type.String({ enum: ["pinned", "active", "superseded", "archived"] })),
  files: Type.Optional(Type.Array(Type.String())),
  tags: Type.Optional(Type.Array(Type.String())),
  supersedes: Type.Optional(Type.String()),
  force_new: Type.Optional(Type.Boolean()),
  dry_run: Type.Optional(Type.Boolean()),
  id: Type.Optional(Type.String()),
  summary: Type.Optional(Type.String()),
  next_steps: Type.Optional(Type.Array(Type.String())),
  vrf_receipt: Type.Optional(Type.String()),
  source_file: Type.Optional(Type.String()),
  source_sha256: Type.Optional(Type.String()),
  source_pages: Type.Optional(Type.String()),
  force: Type.Optional(Type.Boolean()),
  memory_root: Type.Optional(Type.String()),
});

export function registerMemoryPack(
  pi: ExtensionAPI,
  worker: HomunculusWorker,
  initialCwd: string,
  onBackendDetected: (backend: "Nomic" | "FTS5", ctx?: ExtensionContext) => void,
  stats?: HomunculusSessionStats,
): void {
  let activeProject: string | null = null;
  let pendingCompactAnchor: { content: string; pinnedCount: number; elapsedMs: number } | null = null;

  const memoryTool: ToolDefinition<typeof memorySchema, any> = {
    name: "homunculus_memory",
    label: "homunculus_memory",
    description: "Project memory vault: kickstart (1x), recall, remember, update, handoff, distill.",
    promptSnippet: "Memory: kickstart, recall, remember, update, handoff, distill",
    parameters: memorySchema,
    renderResult(result, options, theme, context) {
      const badge = (result.details as { badge?: string } | undefined)?.badge;
      const comp = asTextComp(context.lastComponent);
      if (!options.expanded && !context.isError && badge) {
        comp.setText(`\n${theme.fg("dim", `↳ ${badge}`)}`);
        return comp;
      }
      const text = result.content?.[0]?.type === "text" ? result.content[0].text : "";
      comp.setText(`\n${text}`);
      return comp;
    },
    async execute(_id, params, signal, _onUpdate, ctx) {
      const cwd = ctx?.cwd || initialCwd;
      const args: Record<string, unknown> = { action: params.action };
      const t0 = performance.now();

      if (params.action === "kickstart") {
        const pre = resolveKickstartPreflight(
          params.repo_path ? resolvePath(params.repo_path, cwd) : cwd,
          params.project,
          worker.config.memoryRoot,
          params.memory_root,
        );
        if (pre.kind === "uninitialized") {
          const elapsedMs = Math.round((performance.now() - t0) * 100) / 100;
          stats?.recordMemory("kickstart", 0);
          const telemetry: HomunculusTelemetry = {
            tool: "homunculus_memory",
            action: "kickstart",
            ok: true,
            elapsed_ms: elapsedMs,
            pinned_count: 0,
          };
          return {
            content: [{ type: "text", text: JSON.stringify(pre.payload) }],
            details: { badge: "memory(kickstart) · uninitialized", telemetry },
            isError: false,
          };
        }
        args.project = pre.project;
        activeProject = pre.project;
      } else if (params.project) {
        args.project = params.project;
        activeProject = params.project;
      }
      if (params.repo_path) args.repo_path = resolvePath(params.repo_path, cwd);
      if (params.memory_root) args.memory_root = resolvePath(params.memory_root, cwd);
      const passthroughKeys = [
        "query", "entity", "file_path", "include_archived", "include_references", "limit", "char_budget",
        "title", "body", "type", "status", "files", "tags", "supersedes",
        "force_new", "dry_run", "id", "summary", "next_steps", "vrf_receipt",
        "source_file", "source_sha256", "source_pages", "force",
      ] as const;
      for (const key of passthroughKeys) {
        const val = params[key];
        if (val !== undefined) args[key] = val;
      }

      const res = await worker.callTool("homunculus_memory", args, signal);
      const elapsedMs = Math.round((performance.now() - t0) * 100) / 100;
      const d = res.data;
      const hits = typeof d?.count === "number" ? d.count : 0;
      const pinned = typeof d?.pinned_count === "number" ? d.pinned_count : undefined;
      const searchMode = typeof d?.search_mode === "string"
        ? d.search_mode
        : (typeof d?.retrieval_mode === "string" ? d.retrieval_mode : undefined);
      const driftObj = (d?.git_drift && typeof d.git_drift === "object")
        ? (d.git_drift as Record<string, unknown>)
        : null;
      const driftDetected = typeof driftObj?.drift_detected === "boolean" ? driftObj.drift_detected : undefined;
      stats?.recordMemory(params.action, hits);
      const telemetry: HomunculusTelemetry = {
        tool: "homunculus_memory",
        action: params.action,
        ok: !res.isError,
        elapsed_ms: elapsedMs,
        ...(params.action === "recall" ? { memory_hits: hits } : {}),
        ...(searchMode ? { search_mode: searchMode } : {}),
        ...(pinned !== undefined ? { pinned_count: pinned } : {}),
        ...(driftDetected !== undefined ? { drift_detected: driftDetected } : {}),
      };
      return {
        content: [{ type: "text", text: res.text }],
        details: { badge: formatMemoryBadge(params.action, res.data, res.isError), telemetry },
        isError: res.isError,
      };
    },
  };

  pi.registerTool(memoryTool);

  // Fast async Nomic/FTS5 backend check on session_start (zero tokens, never blocks UI).
  pi.on("session_start", (_event, ctx) => {
    const cwd = ctx?.cwd || initialCwd;
    void probeEmbedBackend(cwd).then((backend) => onBackendDetected(backend, ctx));
  });

  // Option A: Non-destructive compaction boundary hook (NEVER mutates the vault silently).
  pi.on("session_before_compact", async (event, ctx) => {
    const cwd = ctx?.cwd || initialCwd;
    pendingCompactAnchor = null;
    if (!hasConfiguredVault(cwd, worker.config.memoryRoot)) return;
    const project = activeProject || inferActiveProject(cwd, worker.config.memoryRoot);
    const t0 = performance.now();
    try {
      const res = await worker.callTool(
        "homunculus_memory",
        { action: "kickstart", project, repo_path: cwd },
        event.signal,
        4000,
      );
      if (!res.isError && res.data) {
        const pinnedCount = typeof res.data.pinned_count === "number"
          ? res.data.pinned_count
          : (Array.isArray(res.data.pinned_invariants) ? res.data.pinned_invariants.length : 0);
        pendingCompactAnchor = {
          content: buildCompactionAnchor(res.data),
          pinnedCount,
          elapsedMs: Math.round((performance.now() - t0) * 100) / 100,
        };
        if (ctx?.hasUI) {
          ctx.ui.notify(
            `Homunculus Memory (${project}): pinned invariants & handoff anchor queued for post-compact context. ` +
            "Run /handoff or remember(dry_run=true) to capture 1-3 high-surprisal deltas.",
            "info",
          );
        }
      }
    } catch {
      // Fail-open cleanly: never block Pi compaction on memory errors
    }
  });

  pi.on("session_compact", () => {
    if (!pendingCompactAnchor) return;
    const anchor = pendingCompactAnchor;
    pendingCompactAnchor = null;
    try {
      stats?.recordCompactAnchor();
      pi.sendMessage(
        {
          customType: "homunculus-memory-anchor",
          content: anchor.content,
          display: true,
          details: {
            telemetry: {
              tool: "compact_anchor",
              ok: true,
              elapsed_ms: anchor.elapsedMs,
              pinned_count: anchor.pinnedCount,
            } satisfies HomunculusTelemetry,
          },
        },
        { triggerTurn: false },
      );
    } catch {
      // Fail-open if session is not accepting custom messages
    }
  });

  pi.on("session_compact_failed", () => {
    pendingCompactAnchor = null;
  });

  // Option C: Explicit slash commands
  pi.registerCommand("kickstart", {
    description: "Hydrate latest handoff, live git drift, and pinned invariants for the active project",
    handler: async (args, ctx) => {
      const cwd = ctx.cwd || initialCwd;
      const trimmed = (args || "").trim();
      const parts = trimmed ? trimmed.split(/\s+/) : [];
      const project = parts[0] || activeProject || inferActiveProject(cwd, worker.config.memoryRoot);
      const query = parts.slice(1).join(" ").trim();
      activeProject = project;

      const callArgs: Record<string, unknown> = { action: "kickstart", project, repo_path: cwd };
      if (query) callArgs.query = query;
      const res = await worker.callTool("homunculus_memory", callArgs);
      if (res.isError || !res.data) {
        ctx.ui.notify(`Kickstart failed (${project}): ${res.text}`, "error");
        return;
      }
      const anchor = buildCompactionAnchor(res.data);
      pi.sendMessage(
        {
          customType: "homunculus-kickstart",
          content: `${anchor}\n\nFull Kickstart Payload:\n\`\`\`json\n${res.text}\n\`\`\``,
          display: true,
        },
        { triggerTurn: false },
      );
      ctx.ui.notify(formatMemoryBadge("kickstart", res.data, false), "info");
    },
  });

  pi.registerCommand("remember", {
    description: "Preview and capture a high-surprisal atomic memory (dry_run reconsolidation first)",
    handler: async (args, ctx) => {
      const text = (args || "").trim();
      if (!text) {
        ctx.ui.notify("Usage: /remember <lesson or engineering invariant to evaluate & save>", "info");
        return;
      }
      const project = activeProject || inferActiveProject(ctx.cwd || initialCwd, worker.config.memoryRoot);
      pi.sendUserMessage(
        `Evaluate this candidate memory for project \`${project}\`: ${text}\n` +
        "1. Check surprisal (skip trivial/derivable facts).\n" +
        "2. Run `homunculus_memory(action=\"remember\", project=\"" + project + "\", ..., dry_run=true)` first " +
        "to surface any Nomic >=0.80 advisory or >=0.86 conflict matches.\n" +
        "3. Present the dry-run preview (and whether to create, update, or supersede) and confirm before writing.",
      );
    },
  });

  pi.registerCommand("handoff", {
    description: "Reflect on 1-3 high-surprisal deltas (dry_run preview) and stage a dated git-anchored handoff",
    handler: async (args, ctx) => {
      const cwd = ctx.cwd || initialCwd;
      const extra = (args || "").trim();
      const project = activeProject || inferActiveProject(cwd, worker.config.memoryRoot);
      if (project === "global") {
        pi.sendUserMessage(
          `Run the Homunculus Reflect workflow from non-project directory \`${cwd}\`${extra ? ` — focus: ${extra}` : ""}:\n` +
          "1. Propose 1-3 high-surprisal workstation/cross-project memories using `homunculus_memory(action=\"remember\", project=\"global\", ..., dry_run=true)`.\n" +
          "2. Note that dated git-anchored handoffs require an initialized project; ask whether to save these `global` memories only or target a specific initialized project.\n" +
          "3. STOP and wait for one-shot confirmation before writing.",
        );
        return;
      }
      const adminScript = path.join(worker.config.installedRoot, "skills", "memory", "scripts", "memory_admin.py");
      const pyCmd = /\s/.test(worker.config.pythonBin) ? `"${worker.config.pythonBin}"` : worker.config.pythonBin;
      pi.sendUserMessage(
        `Run the Homunculus Reflect + Handoff workflow for project \`${project}\` (repo: \`${cwd}\`)${extra ? ` — focus: ${extra}` : ""}:\n` +
        `1. Check quarantined staged breadcrumbs via \`${pyCmd} -B "${adminScript}" staged --project "${project}"\` if any were harvested.\n` +
        "2. Propose 1-3 high-surprisal memories from this session (plus top staged candidates worth promoting) and preview each with " +
        "`homunculus_memory(action=\"remember\", ..., dry_run=true)` so all Nomic >=0.80 reconsolidation matches and `⚠` warnings are visible.\n" +
        "3. Draft the dated handoff summary + concrete next steps (include any VRF- receipts).\n" +
        "4. STOP and ask for one-shot confirmation before writing memories, clearing staged items, or calling `homunculus_memory(action=\"handoff\", ...)`.",
      );
    },
  });

  pi.registerCommand("distill", {
    description: "Extract and distill a document into a referenced Obsidian sheet (dry_run preview + approval first)",
    handler: async (args, ctx) => {
      const cwd = ctx.cwd || initialCwd;
      const raw = (args || "").trim();
      if (!raw) {
        ctx.ui.notify("Usage: /distill <source_file> [pages] [focus notes]", "info");
        return;
      }
      const tokens = (raw.match(/"[^"]*"|'[^']*'|\S+/g) || []).map((t) =>
        t.replace(/^["']|["']$/g, ""),
      );
      const srcPath = resolvePath(tokens[0] || "", cwd);
      const rest = tokens.slice(1).join(" ").trim();
      const project = activeProject || inferActiveProject(cwd, worker.config.memoryRoot);
      const adminScript = path.join(worker.config.installedRoot, "skills", "memory", "scripts", "memory_admin.py");
      const pyCmd = /\s/.test(worker.config.pythonBin) ? `"${worker.config.pythonBin}"` : worker.config.pythonBin;
      pi.sendUserMessage(
        `Distill document \`${srcPath}\` for project \`${project}\`${rest ? ` (${rest})` : ""}:\n` +
        `1. Extract anchored text and SHA-256 via \`${pyCmd} -B "${adminScript}" extract "${srcPath}"\` (add \`--pages\` if scoped; if \`host_multimodal_required\`, read the document directly).\n` +
        "2. Draft a concise Markdown reference sheet with inline `[p. N]` / `#L` citations and a `## References` section.\n" +
        `3. Preview first via \`homunculus_memory(action="distill", project="${project}", ..., dry_run=true)\`.\n` +
        "4. Inspect `warnings`, `section_conflicts`, and content for errata or contradictions—emit bold `⚠` callouts pinned to exact sections/`MEM-*` IDs if flagged (zero clutter if clean), then STOP for one-shot approval before writing (`dry_run=false`).",
      );
    },
  });

  pi.registerCommand("memory", {
    description: "Memory admin & onboarding: status | audit | rebuild-index | init-project | onboard",
    handler: async (args, ctx) => {
      const cwd = ctx.cwd || initialCwd;
      const rawArgs = (args || "").trim();
      const tokens = (rawArgs.match(/"[^"]*"|'[^']*'|\S+/g) || []).map((t) =>
        t.replace(/^["']|["']$/g, ""),
      );
      const sub = (tokens[0] || "status").toLowerCase();
      const rest = tokens.slice(1);

      if (sub === "onboard") {
        const proj = rest[0] || "";
        const targetRepo = rest[1] ? resolvePath(rest[1], cwd) : cwd;
        const extraNote = rest.slice(2).join(" ").trim();
        const adminScript = path.join(worker.config.installedRoot, "skills", "memory", "scripts", "memory_admin.py");
        const pyCmd = /\s/.test(worker.config.pythonBin) ? `"${worker.config.pythonBin}"` : worker.config.pythonBin;
        pi.sendUserMessage(
          `Onboard ${proj ? `project \`${proj}\`` : "a new project"} at repo \`${targetRepo}\`${extraNote ? ` (${extraNote})` : ""} into Homunculus Memory:\n` +
          "1. Confirm the project key, `entity` (ownership/isolation slug such as brand, `personal`, or client name keeping separate worlds firewalled), and `compartment` (`private` for internal repos, `public` for open-source repos, `cleanroom` for zero-identity public repos) with a brief 1-line explanation—never guess entity boundaries.\n" +
          `2. Once confirmed, initialize \`_project.md\` by running: \`${pyCmd} -B "${adminScript}" init-project <project> --entity <entity> --compartment <compartment> --repo-path "${targetRepo}"\`.\n` +
          "3. Inspect the repo's load-bearing foundations (README, configs/manifests, build/test setup, git HEAD).\n" +
          "4. Preview 2-5 high-surprisal initial memories (`invariant`/`decision`/`trap`) via `homunculus_memory(action=\"remember\", ..., dry_run=true)` plus a baseline `handoff`, and ask for one-shot confirmation before writing.",
        );
        return;
      }

      if (sub === "init-project") {
        if (rest.length === 0) {
          ctx.ui.notify(
            "Usage: /memory init-project <project> --entity <ent> [--compartment private|public|cleanroom] [--repo-path <path>]",
            "info",
          );
          return;
        }
        const cliArgs = ["init-project", ...rest];
        if (!rest.includes("--repo-path")) {
          cliArgs.push("--repo-path", cwd);
        }
        const res = await runMemoryAdminCli(worker, cliArgs, cwd);
        if (res.code !== 0) {
          ctx.ui.notify(`init-project failed: ${(res.stderr || res.stdout).trim() || "unknown error"}`, "error");
          return;
        }
        activeProject = rest[0];
        ctx.ui.notify(res.stdout.trim().slice(0, 1200) || `Initialized project ${rest[0]}`, "info");
        return;
      }

      if (!["status", "audit", "rebuild-index"].includes(sub)) {
        ctx.ui.notify("Usage: /memory [status | audit | rebuild-index | init-project ... | onboard <project> [path]]", "info");
        return;
      }
      const cliArgs = sub === "status" ? ["status", "--cwd", cwd, "--json"] : [sub];
      const res = await runMemoryAdminCli(worker, cliArgs, cwd);
      if (sub === "status") {
        void probeEmbedBackend(cwd).then((b) => onBackendDetected(b, ctx));
      }
      if (res.code !== 0 && !res.stdout.trim()) {
        ctx.ui.notify(`Homunculus memory ${sub} failed: ${res.stderr.trim() || "unknown error"}`, "error");
        return;
      }
      const summary = res.stdout.trim().slice(0, 1400);
      ctx.ui.notify(summary || `memory ${sub} complete (exit ${res.code})`, res.code === 0 ? "info" : "warning");
    },
  });
}
