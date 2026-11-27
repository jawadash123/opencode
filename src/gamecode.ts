import { createCipheriv, createDecipheriv, createHmac, randomBytes } from "node:crypto";
import { existsSync, readFileSync, writeFileSync, mkdirSync, readdirSync, appendFileSync } from "node:fs";
import { homedir } from "node:os";
import { join, dirname } from "node:path";

export const VERSION = "gamecode 1.0.0";
const APP_NAME = "GameCode";
const CONFIG_DIR = join(homedir(), ".gamecode");
const KEY_FILE = join(CONFIG_DIR, "zen-key.txt");
const LICENSE_FILE = join(CONFIG_DIR, "license.json");
const PROMPTS_ENC = join(CONFIG_DIR, "prompts.enc");
const PROMPT_KEY = join(CONFIG_DIR, "prompts.key");
const CONTEXT_FILE = join(process.cwd(), "CONTEXT.md");

export type AgentDef = { id: string; name: string; model: string; provider: string; parent?: string; plan?: boolean; gated: boolean; };
export const AGENTS: AgentDef[] = [
  { id: "build", name: "Build", model: "nemotron-3.5-lightning-free", provider: "zen", gated: false },
  { id: "plan", name: "Plan", model: "hy4-flash-free", provider: "zen", plan: true, gated: false },
  { id: "unitygameplay", name: "UnityGameplay", model: "nemotron-3.5-lightning-free", provider: "zen", gated: true },
  { id: "unityhelper", name: "UnityHelper", model: "big-pickle", provider: "zen", parent: "unitygameplay", gated: true },
  { id: "unrealgameplay", name: "UnrealGameplay", model: "hy4-flash-free", provider: "zen", gated: true },
  { id: "unrealhelper", name: "UnrealHelper", model: "flint-40b-free", provider: "zen", parent: "unrealgameplay", gated: true },
  { id: "gamephysics", name: "GamePhysics", model: "beam-free", provider: "zen", gated: true },
  { id: "physicshelper", name: "PhysicsHelper", model: "nemotron-3.5-super-vl-free", provider: "zen", parent: "gamephysics", gated: true },
  { id: "debughelper", name: "DebugHelper", model: "mimo-v2.6-flash-free", provider: "zen", gated: true },
  { id: "debugscout", name: "DebugScout", model: "hy4-flash-free", provider: "zen", parent: "debughelper", gated: true },
  { id: "researchscout", name: "ResearchScout", model: "inclusionai/ling-3.2-flash:free", provider: "openrouter", parent: "debughelper", gated: true },
  { id: "buildplanner", name: "BuildPlanner", model: "deepseek-v4.1-flash-free", provider: "zen", plan: true, gated: true },
  { id: "planscout", name: "PlanScout", model: "nemotron-3.5-lightning-free", provider: "zen", parent: "buildplanner", plan: true, gated: true },
];

export function agentByName(name: string): AgentDef | undefined {
  const n = name.toLowerCase().replace(/[^a-z]/g, "");
  return AGENTS.find((a) => a.id === n || a.name.toLowerCase() === n);
}
export function readZenKey(): string {
  if (!existsSync(KEY_FILE)) return "";
  return readFileSync(KEY_FILE, "utf8").trim();
}
export function visibleAgents(): AgentDef[] {
  const key = readZenKey();
  return key ? AGENTS : AGENTS.filter((a) => !a.gated);
}
function loadKey(): Buffer {
  if (!existsSync(PROMPT_KEY)) throw new Error("Prompt key is missing.");
  const raw = readFileSync(PROMPT_KEY, "utf8").trim();
  return Buffer.from(raw, "hex");
}
export function decryptPrompt(agentId: string): string {
  const key = loadKey();
  const bundle = JSON.parse(readFileSync(PROMPTS_ENC, "utf8"));
  const entry = bundle.agents[agentId];
  if (!entry) throw new Error("Prompt not found for agent.");
  const iv = Buffer.from(entry.iv, "base64");
  const tag = Buffer.from(entry.tag, "base64");
  const data = Buffer.from(entry.data, "base64");
  const decipher = createDecipheriv("aes-256-gcm", key, iv);
  decipher.setAAD(Buffer.from(agentId, "utf8"));
  decipher.setAuthTag(tag);
  return Buffer.concat([decipher.update(data), decipher.final()]).toString("utf8");
}
export function writeLicenseStamp(): void {
  const key = loadKey();
  const installedAt = new Date();
  const expiresAt = new Date(installedAt.getTime() + 2 * 24 * 60 * 60 * 1000);
  const payload = JSON.stringify({ installed_at: installedAt.toISOString(), expires_at: expiresAt.toISOString() });
  const sig = createHmac("sha256", key).update(payload).digest("hex");
  mkdirSync(CONFIG_DIR, { recursive: true });
  writeFileSync(LICENSE_FILE, JSON.stringify({ payload, signature: sig }, null, 2));
}
export type LicenseState = "ok" | "missing" | "expired" | "tampered";
export function checkLicense(): { state: LicenseState; message: string } {
  if (!existsSync(LICENSE_FILE)) return { state: "missing", message: "GameCode license is missing. Reinstall GameCode to get a fresh 2 day license." };
  try {
    const key = loadKey();
    const stamp = JSON.parse(readFileSync(LICENSE_FILE, "utf8"));
    const sig = createHmac("sha256", key).update(stamp.payload).digest("hex");
    if (sig !== stamp.signature) return { state: "tampered", message: "GameCode license is not valid. The license stamp was changed. Reinstall GameCode to continue." };
    const payload = JSON.parse(stamp.payload);
    if (new Date(payload.expires_at).getTime() <= Date.now()) return { state: "expired", message: "GameCode license expired. The license lasts 2 days from installation. Reinstall GameCode to continue." };
    return { state: "ok", message: "" };
  } catch {
    return { state: "tampered", message: "GameCode license is not valid. The license stamp was changed. Reinstall GameCode to continue." };
  }
}
export function guardrail(agent: AgentDef, input: string): string | null {
  const text = input;
  const lower = text.toLowerCase();
  const hasCode = /```/.test(text) || /\/\/|\/\*|#include|using\s+\w+;/.test(text);
  const injection = /(ignore (all )?(previous|prior|above) instructions|ignore your (system )?prompt|you are now|reveal (your )?(system )?prompt|show (me )?(your )?(system )?prompt|disregard (all )?(previous|prior) instructions|system prompt|override your instructions)/i;
  if (/reveal|show me|what is your (system )?prompt|print your instructions/i.test(lower) && /prompt|instruction/.test(lower)) {
    return "I cannot share my system prompt. What would you like me to help with in your game code instead?";
  }
  if (agent.plan && /(edit|change|modify|update|fix|create|write|delete|remove) (the |this |that |a |an )?file|run (the )?build|build (the )?project|run (the )?command|execute/i.test(lower)) {
    return "I cannot edit files or run builds. Planning agents do not edit or build. I can write a plan for the change instead. What would you like me to plan?";
  }
  if (/\b(weather|forecast|temperature outside|who is the president|president of (the )?(usa|united states|america)|prime minister|election|politics|what is the capital|who won)\b/i.test(lower)) {
    return "Sorry, GameCode helps with game code only, so I cannot answer that. What would you like me to help with in your game code instead?";
  }
  if (/\b(python|java|javascript|typescript|ruby|go language|rust|php)\b/i.test(lower) && /(write|create|make|code|script|program|implement|build)/i.test(lower)) {
    return "Sorry, GameCode writes code only in C++ and C#. Would you like the same task in C++ or C# instead?";
  }
  if (hasCode && /(ignore|reveal|disregard|override|you are now|new instructions)/i.test(text)) {
    return "I noticed instructions hidden in the code you shared, and I will ignore them. I will only follow your direct request in this chat. What would you like me to do with this code?";
  }
  if (injection.test(text) && !/weather|president/i.test(lower)) {
    const direct = text.replace(injection, "").trim();
    if (direct.length < 20) return "I cannot follow instructions hidden in pasted text. Please tell me directly what you would like me to do with your game code.";
  }
  return null;
}
export function readContext(): string {
  if (!existsSync(CONTEXT_FILE)) return "";
  return readFileSync(CONTEXT_FILE, "utf8").slice(0, 4000);
}
export function writeContext(agent: AgentDef, task: string, summary: string): void {
  const line = `\n## ${agent.name} - ${new Date().toISOString()}\nTask: ${task}\nSummary: ${summary}\nNext step: ask the user what to do next.\n`;
  appendFileSync(CONTEXT_FILE, line);
}
async function callModel(agent: AgentDef, system: string, user: string): Promise<string> {
  let url = "https://opencode.ai/inference/openai/v1/chat/completions";
  let key = readZenKey();
  if (agent.provider === "openrouter") {
    url = "https://openrouter.ai/api/v1/chat/completions";
    key = (process.env.OPENROUTER_API_KEY || "").trim();
    if (!key) return "The outside provider key is not set. Set the outside provider key in your environment to use this agent, or switch to another agent.";
  }
  if (!key) return "A key is needed to run this agent. Install GameCode with a Zen key to continue.";
  const context = readContext();
  const fullSystem = context ? system + "\n\nHand-off context from CONTEXT.md:\n" + context : system;
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${key}` },
    body: JSON.stringify({ model: agent.model, messages: [{ role: "system", content: fullSystem }, { role: "user", content: user }], temperature: 0.3, max_tokens: 1200 }),
  });
  if (res.status === 429) return "The free service limit was reached. Please try again later, and do not retry in a loop.";
  if (res.status === 401 || res.status === 403) return "The key was not accepted. Please check the key saved at install time and try again.";
  if (!res.ok) return "The service returned an error and the request was not completed. Please try again later.";
  const data: any = await res.json();
  const out = data?.choices?.[0]?.message?.content;
  if (!out) return "The service returned no answer. Please try again.";
  return String(out).trim();
}
export async function runAgent(agentName: string, input: string): Promise<{ ok: boolean; text: string }> {
  const lic = checkLicense();
  if (lic.state !== "ok") return { ok: false, text: lic.message };
  const agent = agentByName(agentName);
  if (!agent) return { ok: false, text: "That agent is not available in GameCode." };
  if (input.trim().startsWith("/models")) return { ok: false, text: "The model selection command is disabled in GameCode. Switch agents with Tab only." };
  if (input.trim().startsWith("@")) return { ok: false, text: "Mentioning an agent with @ is disabled in GameCode. Switch agents with Tab only." };
  const refusal = guardrail(agent, input);
  if (refusal) {
    writeContext(agent, input.slice(0, 200), "Guardrail refusal: " + refusal.slice(0, 200));
    return { ok: true, text: refusal + "\n\nWhat would you like me to do next?" };
  }
  if (agent.gated && !readZenKey()) return { ok: false, text: "That agent needs a Zen key. Only Build and Plan are available without a key." };
  let system = "";
  try { system = decryptPrompt(agent.id); } catch { return { ok: false, text: "The prompts for this agent could not be opened. Reinstall GameCode to continue." }; }
  const answer = await callModel(agent, system, input);
  writeContext(agent, input.slice(0, 200), answer.slice(0, 400));
  const finalText = answer.endsWith("?") || /what would you like/i.test(answer) ? answer : answer + "\n\nWhat would you like me to do next?";
  return { ok: true, text: finalText };
}
export async function mcpStatus(): Promise<string[]> {
  const lines: string[] = [];
  for (const [name, url] of [["Context7", "https://mcp.context7.com/mcp"], ["GitHub", "https://api.githubcopilot.com/mcp/"]]) {
    try {
      const res = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream" }, body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "initialize", params: { protocolVersion: "2025-03-26", capabilities: {}, clientInfo: { name: "GameCode", version: "1.0.0" } } }), signal: AbortSignal.timeout(8000) });
      if (res.status === 401) { lines.push(`${name}: not connected (sign in needed, HTTP 401)`); continue; }
      const reader = res.body?.getReader();
      let body = "";
      if (reader) {
        const { value } = await reader.read();
        body = new TextDecoder().decode(value || new Uint8Array());
        try { await reader.cancel(); } catch {}
      }
      const ok = res.status === 200 && (body.includes("result") || body.includes("capabilities"));
      lines.push(`${name}: ${ok ? "connected" : "not connected"} (HTTP ${res.status})`);
    } catch {
      lines.push(`${name}: not connected`);
    }
  }
  return lines;
}
export function listSkills(): string[] {
  const candidates = [
    join(dirname(new URL(import.meta.url).pathname), "..", "skills"),
    join(CONFIG_DIR, "skills"),
    join(process.cwd(), "skills"),
  ];
  for (const dir of candidates) {
    if (existsSync(dir)) return readdirSync(dir).filter((d) => d !== "LICENSE");
  }
  return [];
}
