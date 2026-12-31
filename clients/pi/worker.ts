/**
 * Persistent NDJSON JSON-RPC 2.0 worker wrapping `python -B -m homunculus mcp`.
 * Zero external dependencies; lazy startup, crash recovery, and clean shutdown.
 */
import { spawn, type ChildProcess } from "node:child_process";
import * as fs from "node:fs";
import * as path from "node:path";
import { fileURLToPath } from "node:url";

export interface HomunculusRuntimeConfig {
  version: string;
  installedRoot: string;
  repoRoot: string;
  pythonBin: string;
  packs: string[];
  devMode: boolean;
  memoryRoot?: string;
}

export interface HomunculusTelemetry {
  tool: "homunculus_verify" | "homunculus_audit" | "homunculus_sandbox" | "homunculus_memory" | "coreguard" | "compact_anchor";
  action?: string;
  ok: boolean;
  elapsed_ms: number;
  receipt?: string;
  unbacked_count?: number;
  tbd_count?: number;
  findings_count?: number;
  exit_code?: number;
  memory_hits?: number;
  search_mode?: string;
  pinned_count?: number;
  drift_detected?: boolean;
}

export class HomunculusSessionStats {
  verifyCalls = 0;
  verifyPassed = 0;
  verifyCaught = 0;
  auditCalls = 0;
  auditFindings = 0;
  sandboxCalls = 0;
  memoryCalls = 0;
  memoryRecalls = 0;
  memoryHits = 0;
  coreGuardBlocks = 0;
  compactAnchors = 0;

  recordVerify(ok: boolean, unbackedCount: number): void {
    this.verifyCalls += 1;
    if (ok) this.verifyPassed += 1;
    else this.verifyCaught += Math.max(1, unbackedCount);
  }

  recordAudit(findingsCount: number): void {
    this.auditCalls += 1;
    this.auditFindings += Math.max(0, findingsCount);
  }

  recordSandbox(): void {
    this.sandboxCalls += 1;
  }

  recordMemory(action: string, hits: number): void {
    this.memoryCalls += 1;
    if (action === "recall") {
      this.memoryRecalls += 1;
      this.memoryHits += Math.max(0, hits);
    }
  }

  recordCoreGuardBlock(): void {
    this.coreGuardBlocks += 1;
  }

  recordCompactAnchor(): void {
    this.compactAnchors += 1;
  }

  formatSummary(): string {
    return (
      `${this.verifyCalls} verify (${this.verifyCaught} caught) · ` +
      `${this.auditCalls} audit (${this.auditFindings} findings) · ` +
      `${this.memoryCalls} memory (${this.memoryHits} recall hits) · ` +
      `${this.sandboxCalls} sandbox · ` +
      `${this.coreGuardBlocks} guard blocks · ` +
      `${this.compactAnchors} anchors`
    );
  }
}

interface PendingCall {
  resolve: (value: Record<string, unknown>) => void;
  reject: (err: Error) => void;
  timer: ReturnType<typeof setTimeout>;
  onAbort?: () => void;
  signal?: AbortSignal;
}

const DEFAULT_TIMEOUT_MS = 120_000;
const MAX_RESTARTS_PER_WINDOW = 3;
const RESTART_WINDOW_MS = 60_000;
const MAX_STDERR_BYTES = 4096;

export function resolvePackageRoot(fromDir?: string): string {
  const base = fromDir ?? path.dirname(fileURLToPath(import.meta.url));
  // Installed layout: <pkg>/extension/worker.ts -> <pkg>/runtime-config.json
  const parent = path.dirname(base);
  if (fs.existsSync(path.join(parent, "runtime-config.json"))) {
    return parent;
  }
  return base;
}

export function loadRuntimeConfig(packageRoot?: string): HomunculusRuntimeConfig {
  const pkgRoot = packageRoot ?? resolvePackageRoot();
  const cfgPath = path.join(pkgRoot, "runtime-config.json");
  let raw: Record<string, unknown> = {};
  try {
    if (fs.existsSync(cfgPath)) {
      const parsed = JSON.parse(fs.readFileSync(cfgPath, "utf-8"));
      if (parsed && typeof parsed === "object") raw = parsed as Record<string, unknown>;
    }
  } catch {
    raw = {};
  }
  const installedRoot = typeof raw.installed_root === "string" && raw.installed_root.trim()
    ? path.resolve(raw.installed_root)
    : pkgRoot;
  const repoRoot = typeof raw.repo_root === "string" && raw.repo_root.trim()
    ? path.resolve(raw.repo_root)
    : installedRoot;
  const pythonBin = typeof raw.python_bin === "string" && raw.python_bin.trim()
    ? raw.python_bin.trim()
    : (process.platform === "win32" ? "python" : "python3");
  const packs = Array.isArray(raw.packs)
    ? raw.packs.map((p) => String(p)).filter(Boolean)
    : ["core"];
  const version = typeof raw.version === "string" && raw.version.trim() ? raw.version.trim() : "2.2.0";
  const devMode = Boolean(raw.dev_mode);
  const memoryRoot = typeof raw.memory_root === "string" && raw.memory_root.trim()
    ? path.resolve(raw.memory_root.trim())
    : undefined;
  return { version, installedRoot, repoRoot, pythonBin, packs, devMode, memoryRoot };
}

export class HomunculusWorker {
  readonly config: HomunculusRuntimeConfig;
  private child: ChildProcess | null = null;
  private starting: Promise<void> | null = null;
  private nextId = 1;
  private pending = new Map<number, PendingCall>();
  private readBuf = "";
  private lastStderr = "";
  private stopped = false;
  private restartTimes: number[] = [];

  constructor(config?: Partial<HomunculusRuntimeConfig>, packageRoot?: string) {
    const resolved = loadRuntimeConfig(packageRoot);
    this.config = {
      version: config?.version ?? resolved.version,
      installedRoot: config?.installedRoot ?? resolved.installedRoot,
      repoRoot: config?.repoRoot ?? resolved.repoRoot,
      pythonBin: config?.pythonBin ?? resolved.pythonBin,
      packs: config?.packs ?? resolved.packs,
      devMode: config?.devMode ?? resolved.devMode,
      memoryRoot: config?.memoryRoot ?? resolved.memoryRoot,
    };
  }

  isRunning(): boolean {
    return this.child !== null && !this.child.killed && this.child.exitCode === null;
  }

  warmup(): void {
    if (this.stopped || this.isRunning() || this.starting) return;
    void this.ensureStarted().catch(() => { /* best-effort background warmup */ });
  }

  async ensureStarted(): Promise<void> {
    if (this.stopped) throw new Error("Homunculus worker has been shut down.");
    if (this.isRunning()) return;
    if (this.starting) return this.starting;

    this.starting = this.startInternal().finally(() => {
      this.starting = null;
    });
    return this.starting;
  }

  private async startInternal(): Promise<void> {
    const now = Date.now();
    this.restartTimes = this.restartTimes.filter((t) => now - t < RESTART_WINDOW_MS);
    if (this.restartTimes.length >= MAX_RESTARTS_PER_WINDOW) {
      throw new Error(
        `Homunculus worker restarted ${MAX_RESTARTS_PER_WINDOW} times within 60s. Last stderr: ${this.lastStderr || "(empty)"}`,
      );
    }
    this.restartTimes.push(now);
    this.readBuf = "";
    this.lastStderr = "";

    const pyPathRoot = fs.existsSync(path.join(this.config.installedRoot, "homunculus", "__init__.py"))
      ? this.config.installedRoot
      : this.config.repoRoot;
    const existingPyPath = process.env.PYTHONPATH || "";
    const env: NodeJS.ProcessEnv = {
      ...process.env,
      PYTHONUTF8: "1",
      PYTHONIOENCODING: "utf-8",
      PYTHONPATH: existingPyPath ? `${pyPathRoot}${path.delimiter}${existingPyPath}` : pyPathRoot,
      HOMUNCULUS_INSTALLED_ROOT: this.config.installedRoot,
    };
    if (this.config.memoryRoot && this.config.packs.includes("memory") && !env.HOMUNCULUS_MEMORY_ROOT) {
      env.HOMUNCULUS_MEMORY_ROOT = this.config.memoryRoot;
    }
    if (!fs.existsSync(path.join(this.config.installedRoot, ".homunculus-manifest.json")) && !env.HOMUNCULUS_PACKS) {
      env.HOMUNCULUS_PACKS = this.config.packs.join(",");
    }

    const proc = spawn(this.config.pythonBin, ["-B", "-m", "homunculus", "mcp"], {
      stdio: ["pipe", "pipe", "pipe"],
      env,
      windowsHide: true,
    });
    this.child = proc;

    proc.stdout?.setEncoding("utf-8");
    proc.stdout?.on("data", (chunk: string) => this.handleStdout(chunk));

    proc.stderr?.setEncoding("utf-8");
    proc.stderr?.on("data", (chunk: string) => {
      this.lastStderr = (this.lastStderr + chunk).slice(-MAX_STDERR_BYTES);
    });

    proc.on("error", (err) => {
      this.failAllPending(new Error(`Homunculus worker spawn error: ${err.message}`));
      if (this.child === proc) this.child = null;
    });

    proc.on("exit", (code, signal) => {
      const detail = this.lastStderr.trim() ? ` | stderr: ${this.lastStderr.trim()}` : "";
      this.failAllPending(new Error(`Homunculus worker exited (code=${code}, signal=${signal})${detail}`));
      if (this.child === proc) this.child = null;
    });

    await this.sendRpc("initialize", {
      protocolVersion: "2024-11-05",
      capabilities: {},
      clientInfo: { name: "homunculus-pi", version: this.config.version },
    }, 15_000);
  }

  private handleStdout(chunk: string): void {
    this.readBuf += chunk;
    let idx = this.readBuf.indexOf("\n");
    while (idx !== -1) {
      const line = this.readBuf.slice(0, idx).trim();
      this.readBuf = this.readBuf.slice(idx + 1);
      if (line) this.handleLine(line);
      idx = this.readBuf.indexOf("\n");
    }
  }

  private handleLine(line: string): void {
    let msg: Record<string, unknown>;
    try {
      const parsed = JSON.parse(line);
      if (!parsed || typeof parsed !== "object") return;
      msg = parsed as Record<string, unknown>;
    } catch {
      return;
    }
    const id = typeof msg.id === "number" ? msg.id : null;
    if (id === null) return;
    const req = this.pending.get(id);
    if (!req) return;
    this.pending.delete(id);
    clearTimeout(req.timer);
    if (req.signal && req.onAbort) req.signal.removeEventListener("abort", req.onAbort);

    if (msg.error && typeof msg.error === "object") {
      const errObj = msg.error as { message?: unknown };
      req.reject(new Error(String(errObj.message || "Homunculus RPC error")));
      return;
    }
    const result = (msg.result && typeof msg.result === "object")
      ? (msg.result as Record<string, unknown>)
      : {};
    req.resolve(result);
  }

  private failAllPending(err: Error): void {
    for (const [id, req] of this.pending.entries()) {
      clearTimeout(req.timer);
      if (req.signal && req.onAbort) req.signal.removeEventListener("abort", req.onAbort);
      req.reject(err);
      this.pending.delete(id);
    }
  }

  private sendRpc(
    method: string,
    params: Record<string, unknown>,
    timeoutMs = DEFAULT_TIMEOUT_MS,
    signal?: AbortSignal,
  ): Promise<Record<string, unknown>> {
    const proc = this.child;
    if (!proc || !proc.stdin || proc.killed || proc.exitCode !== null) {
      return Promise.reject(new Error("Homunculus worker is not running."));
    }
    if (signal?.aborted) {
      return Promise.reject(new Error("Homunculus tool call aborted."));
    }

    const id = this.nextId++;
    const payload = JSON.stringify({ jsonrpc: "2.0", id, method, params }) + "\n";

    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        this.pending.delete(id);
        if (signal && onAbort) signal.removeEventListener("abort", onAbort);
        reject(new Error(`Homunculus RPC '${method}' timed out after ${Math.round(timeoutMs / 1000)}s`));
      }, timeoutMs);

      const onAbort = () => {
        this.pending.delete(id);
        clearTimeout(timer);
        reject(new Error(`Homunculus RPC '${method}' aborted.`));
      };
      if (signal) signal.addEventListener("abort", onAbort, { once: true });

      this.pending.set(id, { resolve, reject, timer, onAbort, signal });
      proc.stdin!.write(payload, (err) => {
        if (err) {
          this.pending.delete(id);
          clearTimeout(timer);
          if (signal) signal.removeEventListener("abort", onAbort);
          reject(new Error(`Homunculus worker write failed: ${err.message}`));
        }
      });
    });
  }

  async callTool(
    name: string,
    args: Record<string, unknown>,
    signal?: AbortSignal,
    timeoutMs = DEFAULT_TIMEOUT_MS,
  ): Promise<{ text: string; data: Record<string, unknown> | null; isError: boolean }> {
    await this.ensureStarted();
    const res = await this.sendRpc("tools/call", { name, arguments: args }, timeoutMs, signal);
    const content = Array.isArray(res.content) ? res.content : [];
    const text = content
      .map((item) => (item && typeof item === "object" && typeof (item as { text?: unknown }).text === "string"
        ? (item as { text: string }).text
        : ""))
      .filter(Boolean)
      .join("\n");
    let data: Record<string, unknown> | null = null;
    try {
      const parsed = JSON.parse(text);
      if (parsed && typeof parsed === "object") data = parsed as Record<string, unknown>;
    } catch {
      data = null;
    }
    return { text: text || JSON.stringify(res), data, isError: Boolean(res.isError) };
  }

  async shutdown(): Promise<void> {
    this.stopped = true;
    const proc = this.child;
    this.child = null;
    this.failAllPending(new Error("Homunculus worker shutting down."));
    if (!proc || proc.killed || proc.exitCode !== null) return;
    try {
      proc.stdin?.end();
      proc.kill("SIGTERM");
    } catch {
      // Ignore exit races
    }
  }
}
