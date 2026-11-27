import { AGENTS, VERSION, agentByName, checkLicense, decryptPrompt, listSkills, mcpStatus, readZenKey, runAgent, visibleAgents, writeLicenseStamp } from "./gamecode.ts";
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { homedir } from "node:os";

const args = process.argv.slice(2);
function flag(name: string): string | undefined {
  const i = args.indexOf(name);
  return i >= 0 ? args[i + 1] : undefined;
}
function has(name: string): boolean { return args.includes(name); }

if (has("--version") || has("-v")) { console.log(VERSION); process.exit(0); }
if (has("--gamecode-write-stamp")) {
  try { writeLicenseStamp(); console.log("GameCode license stamp written."); process.exit(0); } catch (e: any) { console.error("Could not write the license stamp: " + e.message); process.exit(1); }
}
if (has("--help") || has("-h")) {
  console.log("gamecode - GameCode, a coding assistant for Unity and Unreal game development.\nUsage: gamecode [--agent <name> --prompt <text>] [--list-agents] [--mcp-status] [--list-skills] [--version]\nSwitch agents with Tab and Shift+Tab. Model selection and @ mentions are disabled.");
  process.exit(0);
}
if (has("--list-agents")) {
  const lic = checkLicense();
  if (lic.state !== "ok") { console.log(lic.message); process.exit(1); }
  console.log("Agents in GameCode:");
  for (const a of visibleAgents()) console.log("- " + a.name + (a.parent ? " (subagent)" : ""));
  console.log("Key: " + (readZenKey() ? "present" : "missing") + ". Switch agents with Tab only.");
  process.exit(0);
}
if (has("--list-skills")) {
  console.log("Skills in GameCode:");
  for (const s of listSkills()) console.log("- " + s);
  process.exit(0);
}
if (has("--mcp-status")) {
  const lic = checkLicense();
  if (lic.state !== "ok") { console.log(lic.message); process.exit(1); }
  console.log("MCP servers in GameCode:");
  for (const l of await mcpStatus()) console.log("- " + l);
  process.exit(0);
}
const agentName = flag("--agent") || "Build";
const prompt = flag("--prompt");
if (prompt !== undefined) {
  const result = await runAgent(agentName, prompt);
  console.log(result.text);
  process.exit(result.ok ? 0 : 1);
}
if (!process.stdin.isTTY) {
  console.log("GameCode is an interactive terminal app. Run it in a terminal, or use --agent and --prompt for one task.");
  process.exit(1);
}
const lic = checkLicense();
if (lic.state !== "ok") { console.log(lic.message); process.exit(1); }
let agents = visibleAgents();
let index = 0;
let input = "";
let history: string[] = [];
function draw() {
  const agent = agents[index];
  process.stdout.write("\x1b[2J\x1b[H");
  console.log("  ██████╗  █████╗ ███╗   ███╗███████╗ ██████╗ ██████╗ ██████╗ ███████╗");
  console.log(" ██╔════╝ ██╔══██╗████╗ ████║██╔════╝██╔════╝██╔═══██╗██╔══██╗██╔════╝");
  console.log(" ██║  ███╗███████║██╔████╔██║█████╗  ██║     ██║   ██║██║  ██║█████╗  ");
  console.log(" ██║   ██║██╔══██║██║╚██╔╝██║██╔══╝  ██║     ██║   ██║██║  ██║██╔══╝  ");
  console.log(" ╚██████╔╝██║  ██║██║ ╚═╝ ██║███████╗╚██████╗╚██████╔╝██████╔╝███████╗");
  console.log("  ╚═════╝ ╚═╝  ╚═╝╚═╝     ╚═╝╚══════╝ ╚═════╝ ╚═════╝ ╚═════╝ ╚══════╝");
  console.log("");
  console.log("GameCode, a coding assistant for Unity and Unreal game development.");
  console.log("Agents: " + agents.map((a) => a.name).join(", "));
  console.log("Current agent: " + agent.name);
  console.log("Switch agents with Tab and Shift+Tab. Model selection and @ mentions are disabled.");
  console.log("Type a task in C++ or C#, press Enter to send, Ctrl+C to exit.");
  console.log("------------------------------------------------------------");
  for (const h of history.slice(-12)) console.log(h);
  console.log("");
  process.stdout.write(agent.name + " > " + input);
}
process.stdin.setRawMode(true);
process.stdin.resume();
process.stdin.setEncoding("utf8");
draw();
let escBuf = "";
process.stdin.on("data", async (chunk: string) => {
  for (const ch of chunk) {
    if (ch === "\u0003") { process.stdout.write("\n"); process.exit(0); }
    if (ch === "\t") {
      try { const old = agents[index]; const p = decryptPrompt(old.id); void p; } catch {}
      index = (index + 1) % agents.length;
      draw(); continue;
    }
    if (ch === "\r" || ch === "\n") {
      const task = input; input = "";
      history.push(agents[index].name + " > " + task);
      draw();
      const result = await runAgent(agents[index].name, task);
      history.push(result.text);
      draw(); continue;
    }
    if (ch === "\u007f") { input = input.slice(0, -1); draw(); continue; }
    if (ch >= " " && ch <= "~") { input += ch; draw(); }
  }
});
