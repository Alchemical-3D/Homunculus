/**
 * Native Pi ToolDefinitions for Homunculus v2's 3 deterministic tools:
 *   - homunculus_verify  (VRF-<12hex> claim, math & citation proofs)
 *   - homunculus_audit   (secret/entity boundary, portability, VRF staleness, repo docs)
 *   - homunculus_sandbox (cross-OS CoW isolated dry-run bench)
 */
import * as path from "node:path";
import type { ExtensionAPI, ToolDefinition } from "@earendil-works/pi-coding-agent";
import { Text } from "@earendil-works/pi-tui";
import { Type } from "typebox";
import type { HomunculusWorker } from "./worker.ts";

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

function formatVerifyBadge(data: Record<string, unknown> | null, isError: boolean): string {
  if (!data) return isError ? "verify · error" : "verify · done";
  const ok = data.status === "ok" && data.exit_code === 0 && !isError;
  const receipt = ok && typeof data.receipt === "string" ? data.receipt : "";
  const status = typeof data.status === "string" ? data.status : (data.exit_code === 0 ? "PASS" : "FAIL");
  const unbacked = typeof data.unbacked_count === "number" ? data.unbacked_count : 0;
  const tbd = typeof data.tbd_count === "number" ? data.tbd_count : 0;
  const parts = [receipt || "verify", status];
  if (unbacked > 0) parts.push(`${unbacked} unbacked`);
  if (tbd > 0) parts.push(`${tbd} TBD`);
  return parts.join(" · ");
}

function formatAuditBadge(mode: string, data: Record<string, unknown> | null, isError: boolean): string {
  if (!data) return isError ? `audit(${mode}) · error` : `audit(${mode}) · done`;
  const status = typeof data.status === "string"
    ? data.status
    : (data.passed === true || data.exit_code === 0 ? "PASS" : "FAIL");
  const total = typeof data.total_count === "number"
    ? data.total_count
    : (Array.isArray(data.findings) ? data.findings.length
      : (Array.isArray(data.violations) ? data.violations.length : null));
  return total !== null && total > 0 ? `audit(${mode}) · ${status} (${total})` : `audit(${mode}) · ${status}`;
}

function formatSandboxBadge(mode: string, data: Record<string, unknown> | null, isError: boolean): string {
  if (!data) return isError ? `sandbox(${mode}) · error` : `sandbox(${mode}) · done`;
  if (mode === "status") {
    const tier = typeof data.isolation_tier === "string" ? data.isolation_tier : (typeof data.backend === "string" ? data.backend : "ready");
    return `sandbox(status) · ${tier}`;
  }
  const code = typeof data.exit_code === "number" ? data.exit_code : (isError ? 1 : 0);
  return `sandbox(dry_run) · exit ${code}`;
}

const verifySchema = Type.Object({
  target: Type.String({ description: "Path to target Markdown document to verify" }),
  sources: Type.Array(Type.String(), { minItems: 1, description: "Authoritative source files or directories" }),
  repo_root: Type.Optional(Type.String({ description: "Optional repository root for relative anchors" })),
  no_cache: Type.Optional(Type.Boolean()),
  fail_on_tbd: Type.Optional(Type.Boolean()),
  strict_provenance: Type.Optional(Type.Boolean()),
  write_repo_manifest: Type.Optional(Type.Boolean()),
});

const auditModeUnion = Type.Union([
  Type.Literal("boundary_worktree"),
  Type.Literal("boundary_staged"),
  Type.Literal("boundary_paths"),
  Type.Literal("portability"),
  Type.Literal("repo_docs"),
  Type.Literal("vrf_staleness"),
]);

const auditSchema = Type.Object({
  mode: auditModeUnion,
  repo: Type.Optional(Type.String({ description: "Target repository path (defaults to current working directory)" })),
  paths: Type.Optional(Type.Array(Type.String(), { description: "Explicit paths for mode='boundary_paths'" })),
  safety_config: Type.Optional(Type.String({ description: "Optional safety config JSON path" })),
});

const sandboxSchema = Type.Object({
  mode: Type.Union([Type.Literal("status"), Type.Literal("dry_run")]),
  target_dir: Type.Optional(Type.String({ description: "Workspace directory to clone into CoW sandbox (for dry_run)" })),
  command: Type.Optional(Type.Array(Type.String(), { description: "Command argv array to execute inside sandbox" })),
  timeout_s: Type.Optional(Type.Number({ description: "Timeout in seconds (default 120)" })),
});

export function registerHomunculusTools(pi: ExtensionAPI, worker: HomunculusWorker, initialCwd: string): void {
  const verifyTool: ToolDefinition<typeof verifySchema, any> = {
    name: "homunculus_verify",
    label: "homunculus_verify",
    description: "Deterministic claim, dimensional math, and citation verifier producing a cryptographic VRF-<12hex> receipt.",
    promptSnippet: "Verify doc claims/math against sources -> VRF-<12hex> receipt",
    parameters: verifySchema,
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
      const args: Record<string, unknown> = {
        target: resolvePath(params.target, cwd),
        sources: params.sources.map((s) => resolvePath(s, cwd)),
        no_cache: Boolean(params.no_cache),
        fail_on_tbd: Boolean(params.fail_on_tbd),
        strict_provenance: Boolean(params.strict_provenance),
        write_repo_manifest: Boolean(params.write_repo_manifest),
      };
      if (params.repo_root) args.repo_root = resolvePath(params.repo_root, cwd);
      const res = await worker.callTool("homunculus_verify", args, signal);
      return {
        content: [{ type: "text", text: res.text }],
        details: { badge: formatVerifyBadge(res.data, res.isError) },
        isError: res.isError,
      };
    },
  };

  const auditTool: ToolDefinition<typeof auditSchema, any> = {
    name: "homunculus_audit",
    label: "homunculus_audit",
    description: "Run secret/data-boundary scan, portability check, VRF staleness check, or repo docs audit.",
    promptSnippet: "Audit secrets, portability, VRF staleness, or repo docs",
    parameters: auditSchema,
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
      const args: Record<string, unknown> = { mode: params.mode };
      if (params.mode === "boundary_paths") {
        args.paths = (params.paths || []).map((p) => resolvePath(p, cwd));
      } else {
        args.repo = resolvePath(params.repo || cwd, cwd);
      }
      if (params.safety_config) args.safety_config = resolvePath(params.safety_config, cwd);
      const res = await worker.callTool("homunculus_audit", args, signal);
      return {
        content: [{ type: "text", text: res.text }],
        details: { badge: formatAuditBadge(params.mode, res.data, res.isError) },
        isError: res.isError,
      };
    },
  };

  const sandboxTool: ToolDefinition<typeof sandboxSchema, any> = {
    name: "homunculus_sandbox",
    label: "homunculus_sandbox",
    description: "Cross-OS Copy-on-Write sandbox status and isolated dry-run execution.",
    promptSnippet: "Check CoW sandbox status or run isolated dry-run command",
    parameters: sandboxSchema,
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
      const args: Record<string, unknown> = { mode: params.mode };
      if (params.target_dir) args.target_dir = resolvePath(params.target_dir, cwd);
      if (params.command) args.command = params.command;
      if (typeof params.timeout_s === "number") args.timeout_s = params.timeout_s;
      const timeoutMs = typeof params.timeout_s === "number" ? Math.max(15, params.timeout_s + 15) * 1000 : 135_000;
      const res = await worker.callTool("homunculus_sandbox", args, signal, timeoutMs);
      return {
        content: [{ type: "text", text: res.text }],
        details: { badge: formatSandboxBadge(params.mode, res.data, res.isError) },
        isError: res.isError,
      };
    },
  };

  pi.registerTool(verifyTool);
  pi.registerTool(auditTool);
  pi.registerTool(sandboxTool);
}
