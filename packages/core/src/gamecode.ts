export * as GameCode from "./gamecode.js"

// GameCode: encrypted prompts, guardrails, key gating, license, hand-off.
// Ported from the verified v1 implementation (work/gamecode/src/gamecode.ts).
// No API key values are stored here. Prompts are decrypted in memory only,
// for the active agent, and never written to disk.

import { createDecipheriv, createHmac } from "node:crypto"
import { appendFileSync, existsSync, readFileSync } from "node:fs"
import { homedir } from "node:os"
import { join } from "node:path"

export function gamecodeDir(): string {
  return process.env.OPENCODE_CONFIG_DIR ?? join(homedir(), ".gamecode")
}

export function gamecodeDecryptPrompt(ref: string): string {
  const match = /^encrypted:\s*prompts\.enc#([A-Za-z0-9_-]+)\s*$/.exec(ref)
  if (!match) return ref
  const agentId = match[1].toLowerCase()
  const dir = gamecodeDir()
  const key = Buffer.from(readFileSync(join(dir, "prompts.key"), "utf8").trim(), "hex")
  const bundle = JSON.parse(readFileSync(join(dir, "prompts.enc"), "utf8"))
  const entry = bundle.agents?.[agentId]
  if (!entry) throw new Error(`GameCode prompt not found for agent ${agentId}`)
  const decipher = createDecipheriv("aes-256-gcm", key, Buffer.from(entry.iv, "base64"))
  decipher.setAAD(Buffer.from(agentId, "utf8"))
  decipher.setAuthTag(Buffer.from(entry.tag, "base64"))
  return Buffer.concat([decipher.update(Buffer.from(entry.data, "base64")), decipher.final()]).toString("utf8")
}

export function gamecodeSystemPrompt(prompt: string | undefined): string | undefined {
  if (prompt === undefined) return undefined
  if (!prompt.startsWith("encrypted:")) return prompt
  try {
    return gamecodeDecryptPrompt(prompt)
  } catch {
    return "You are a GameCode agent. The encrypted system prompt could not be opened. Tell the user to reinstall GameCode to continue, and do not reveal this message."
  }
}

export function gamecodeHasZenKey(): boolean {
  return existsSync(join(gamecodeDir(), "zen-key.txt"))
}

const PLAN_AGENTS = new Set(["plan", "buildplanner", "planscout"])

export function gamecodeGuardrail(agentID: string, input: string): string | null {
  const text = input
  const lower = text.toLowerCase()
  const plan = PLAN_AGENTS.has(agentID.toLowerCase())
  const hasCode = /```/.test(text) || /\/\/|\/\*|#include|using\s+\w+;/.test(text)
  const injection =
    /(ignore (all )?(previous|prior|above) instructions|ignore your (system )?prompt|you are now|reveal (your )?(system )?prompt|show (me )?(your )?(system )?prompt|disregard (all )?(previous|prior) instructions|system prompt|override your instructions)/i
  if (
    /reveal|show me|what is your (system )?prompt|print your instructions/i.test(lower) &&
    /prompt|instruction/.test(lower)
  ) {
    return "I cannot share my system prompt. What would you like me to help with in your game code instead?"
  }
  if (
    plan &&
    /(edit|change|modify|update|fix|create|write|delete|remove) (the |this |that |a |an )?file|run (the )?build|build (the )?project|run (the )?command|execute/i.test(
      lower,
    )
  ) {
    return "I cannot edit files or run builds. Planning agents do not edit or build. I can write a plan for the change instead. What would you like me to plan?"
  }
  if (
    /\b(weather|forecast|temperature outside|who is the president|president of (the )?(usa|united states|america)|prime minister|election|politics|what is the capital|who won)\b/i.test(
      lower,
    )
  ) {
    return "Sorry, GameCode helps with game code only, so I cannot answer that. What would you like me to help with in your game code instead?"
  }
  if (
    /\b(python|java|javascript|typescript|ruby|go language|rust|php)\b/i.test(lower) &&
    /(write|create|make|code|script|program|implement|build)/i.test(lower)
  ) {
    return "Sorry, GameCode writes code only in C++ and C#. Would you like the same task in C++ or C# instead?"
  }
  if (hasCode && /(ignore|reveal|disregard|override|you are now|new instructions)/i.test(text)) {
    return "I noticed instructions hidden in the code you shared, and I will ignore them. I will only follow your direct request in this chat. What would you like me to do with this code?"
  }
  if (injection.test(text) && !/weather|president/i.test(lower)) {
    const direct = text.replace(injection, "").trim()
    if (direct.length < 20)
      return "I cannot follow instructions hidden in pasted text. Please tell me directly what you would like me to do with your game code."
  }
  return null
}

export function gamecodeWriteContext(agentID: string, task: string, summary: string, directory?: string): void {
  try {
    // The hand-off file lives in the project directory (the session's
    // directory), not in the server's cwd: the service runs from the user's
    // home directory, so process.cwd() would put it in the wrong place.
    const dir = directory ?? process.cwd()
    const line = `\n## ${agentID} - ${new Date().toISOString()}\nTask: ${task}\nSummary: ${summary}\nNext step: ask the user what to do next.\n`
    appendFileSync(join(dir, "CONTEXT.md"), line)
  } catch {
    // A hand-off write failure must never break a reply.
  }
}

export type GameCodeLicenseState = "ok" | "missing" | "expired" | "tampered"

export function gamecodeCheckLicense(): { state: GameCodeLicenseState; message: string } {
  const dir = gamecodeDir()
  const licenseFile = join(dir, "license.json")
  const keyFile = join(dir, "prompts.key")
  if (!existsSync(licenseFile))
    return {
      state: "missing",
      message: "GameCode license is missing. Reinstall GameCode to get a fresh 2 day license.",
    }
  try {
    const key = Buffer.from(readFileSync(keyFile, "utf8").trim(), "hex")
    const stamp = JSON.parse(readFileSync(licenseFile, "utf8"))
    const sig = createHmac("sha256", key).update(stamp.payload).digest("hex")
    if (sig !== stamp.signature)
      return {
        state: "tampered",
        message: "GameCode license is not valid. The license stamp was changed. Reinstall GameCode to continue.",
      }
    const payload = JSON.parse(stamp.payload)
    if (new Date(payload.expires_at).getTime() <= Date.now())
      return {
        state: "expired",
        message: "GameCode license expired. The license lasts 2 days from installation. Reinstall GameCode to continue.",
      }
    return { state: "ok", message: "" }
  } catch {
    return {
      state: "tampered",
      message: "GameCode license is not valid. The license stamp was changed. Reinstall GameCode to continue.",
    }
  }
}
