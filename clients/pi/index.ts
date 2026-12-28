/**
 * Native Pi Extension entrypoint for Homunculus v2 (`~/.pi/agent/homunculus/extension/index.ts`).
 *
 * Design principles:
 * - Standalone & portable: zero coupling to any other harness or extension.
 * - Zero clobbering of user `~/.pi/agent/AGENTS.md` or `~/.pi/agent/mcp.json`.
 * - Single warm Python worker (`python -B -m homunculus mcp`) for all deterministic tools.
 * - In-process <1ms CoreGuard on `tool_call` protecting the installed Homunculus runtime.
 * - Optional Memory Pack conditionally registered ONLY when `"memory"` is in `packs`.
 * - Zero-token footer status bar + `/homunculus` utility command.
 */
import * as fs from "node:fs";
import * as path from "node:path";
import type { ExtensionAPI, ExtensionContext } from "@earendil-works/pi-coding-agent";
import { evaluateCoreGuard } from "./guard.ts";
import { registerMemoryPack } from "./memory.ts";
import { registerHomunculusTools } from "./tools.ts";
import { HomunculusSessionStats, HomunculusWorker, resolvePackageRoot } from "./worker.ts";

export { evaluateCoreGuard, isPathWithin } from "./guard.ts";

function loadAgentsRules(packageRoot: string): string {
  const rulesPath = path.join(packageRoot, "rules", "AGENTS.md");
  try {
    if (fs.existsSync(rulesPath)) {
      return fs.readFileSync(rulesPath, "utf-8").trim();
    }
  } catch {
    // Fail-open if rules file missing
  }
  return "";
}

export default function homunculusPiExtension(pi: ExtensionAPI): void {
  const packageRoot = resolvePackageRoot();
  const worker = new HomunculusWorker(undefined, packageRoot);
  const agentsRules = loadAgentsRules(packageRoot);
  const hasMemoryPack = worker.config.packs.includes("memory");
  const stats = new HomunculusSessionStats();
  let memoryBackend: "Nomic" | "FTS5" = "FTS5";

  const setStatus = (ctx: ExtensionContext | undefined) => {
    if (!ctx?.hasUI) return;
    const guardLabel = worker.config.devMode ? "CoreGuard OFF (dev)" : "CoreGuard ON";
    const packsLabel = worker.config.packs.join(",");
    const suffix = hasMemoryPack ? ` · ${memoryBackend}` : "";
    ctx.ui.setStatus("homunculus", `Homunculus v${worker.config.version} · ${packsLabel} · ${guardLabel}${suffix}`);
  };

  registerHomunculusTools(pi, worker, process.cwd(), stats);

  if (hasMemoryPack) {
    registerMemoryPack(pi, worker, process.cwd(), (backend, ctx) => {
      memoryBackend = backend;
      setStatus(ctx);
    }, stats);
  }

  pi.on("session_start", (_event, ctx) => {
    setStatus(ctx);
    worker.warmup();
  });

  pi.on("before_agent_start", (event) => {
    if (!agentsRules) return;
    return {
      systemPrompt: `${event.systemPrompt}\n\n${agentsRules}\n`,
    };
  });

  pi.on("tool_call", (event, ctx) => {
    const input = (event.input && typeof event.input === "object")
      ? (event.input as Record<string, unknown>)
      : {};
    const reason = evaluateCoreGuard(
      event.toolName,
      input,
      worker.config.installedRoot,
      worker.config.devMode,
      ctx?.cwd || process.cwd(),
    );
    if (reason) {
      stats.recordCoreGuardBlock();
      return { block: true, reason };
    }
  });

  pi.registerCommand("homunculus", {
    description: "Show Homunculus v2 status, installed packs, and CoreGuard state",
    handler: async (args, ctx) => {
      const sub = (args || "").trim().toLowerCase();
      if (sub === "audit") {
        const res = await worker.callTool("homunculus_audit", { mode: "boundary_worktree", repo: ctx.cwd });
        ctx.ui.notify(`Homunculus audit (${ctx.cwd}): ${res.isError ? "ERROR" : "complete"}`, res.isError ? "error" : "info");
        return;
      }
      const cfg = worker.config;
      const toolList = hasMemoryPack
        ? "homunculus_verify, homunculus_audit, homunculus_sandbox, homunculus_memory"
        : "homunculus_verify, homunculus_audit, homunculus_sandbox";
      const lines = [
        `Homunculus v${cfg.version} (${cfg.devMode ? "dev" : "locked"})`,
        `Packs: ${cfg.packs.join(", ")}`,
        `CoreGuard: ${cfg.devMode ? "OFF" : "ON"} (${cfg.installedRoot})`,
        `Worker: ${worker.isRunning() ? "warm" : "idle (lazy)"} · ${cfg.pythonBin}`,
        `Tools: ${toolList}`,
      ];
      if (hasMemoryPack) {
        lines.push(`Memory Backend: ${memoryBackend}`);
      }
      lines.push(`Session: ${stats.formatSummary()}`);
      ctx.ui.notify(lines.join("\n"), "info");
    },
  });

  pi.on("session_shutdown", async () => {
    await worker.shutdown();
  });
}
