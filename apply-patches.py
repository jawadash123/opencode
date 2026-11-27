#!/usr/bin/env python3
"""Apply the GameCode v2 patches to the upstream copy in work/gamecode-v2/upstream/.

Run only AFTER the baseline build finishes, so the baseline binary stays clean.
Every replacement is an exact-string match asserted to occur exactly once.
Usage: python3 apply-patches.py
"""
import sys
from pathlib import Path

ROOT = Path.home() / "workspace/goals/gamecode-ai-prompt-engineer-test-task/work/gamecode-v2/upstream"

PATCHES = []

def patch(rel, old, new):
    PATCHES.append((rel, old, new))

# 1. GAMECODE logo (GAME left, CODE right; narrow variant GC)
patch("packages/tui/src/logo.ts",
"""export const logo = {
  left: ["                   ", "█▀▀█ █▀▀█ █▀▀█ █▀▀▄", "█__█ █__█ █^^^ █__█", "▀▀▀▀ █▀▀▀ ▀▀▀▀ ▀~~▀"],
  right: ["             ▄     ", "█▀▀▀ █▀▀█ █▀▀█ █▀▀█", "█___ █__█ █__█ █^^^", "▀▀▀▀ ▀▀▀▀ ▀▀▀▀ ▀▀▀▀"],
}

export const go = {
  left: ["    ", "█▀▀▀", "█_^█", "▀▀▀▀"],
  right: ["    ", "█▀▀█", "█__█", "▀▀▀▀"],
}""",
"""export const logo = {
  left: ["                   ", "█▀▀█ █▀▀█ █__█ █▀▀█", "█_^^ █▀▀█ █▀▀█ █^^^", "▀▀▀█ █__█ █__█ ▀▀▀▀"],
  right: ["             ▄     ", "█▀▀▀ █▀▀█ █▀▀█ █▀▀█", "█___ █__█ █__█ █^^^", "▀▀▀▀ ▀▀▀▀ ▀▀▀▀ ▀▀▀▀"],
}

export const go = {
  left: ["    ", "█▀▀█", "█_^^", "▀▀▀█"],
  right: ["    ", "█▀▀▀", "█___", "▀▀▀▀"],
}""")

# 2a. Decrypt prompts in the v1 config migration (import)
patch("packages/core/src/v1/config/migrate.ts",
"""import { ConfigAgentV1 } from "./agent.js\"""",
"""import { ConfigAgentV1 } from "./agent.js"
import { gamecodeSystemPrompt } from "../../gamecode.js\"""")

# 2b. Decrypt prompts in the v1 config migration (system field)
patch("packages/core/src/v1/config/migrate.ts",
"""      system: info.prompt,""",
"""      // GameCode: an "encrypted: prompts.enc#<id>" prompt is decrypted in
      // memory only; anything else passes through unchanged.
      system: gamecodeSystemPrompt(info.prompt),""")

# 3a. Key gating in the agent plugin (import)
patch("packages/core/src/config/plugin/agent.ts",
"""import { ConfigAgentV1 } from "../../v1/config/agent.js\"""",
"""import { ConfigAgentV1 } from "../../v1/config/agent.js"
import { gamecodeHasZenKey } from "../../gamecode.js\"""")

# 3b. Key gating in the agent plugin (transform tail)
patch("packages/core/src/config/plugin/agent.ts",
"""            if (item.permissions !== undefined) {
              agent.permissions.push(...expandPermissions(item.permissions, global.home))
            }
          })
        }
      }
    })""",
"""            if (item.permissions !== undefined) {
              agent.permissions.push(...expandPermissions(item.permissions, global.home))
            }
          })
        }
      }

      // GameCode: without a Zen key only Build and Plan are available.
      if (!gamecodeHasZenKey()) {
        for (const current of editor.list()) {
          if (String(current.id) !== "build" && String(current.id) !== "plan") editor.remove(current.id)
        }
      }
    })""")

# 4a. Guardrails in Session.prompt (import)
patch("packages/core/src/session/session.ts",
"""import { SessionSynthetic } from "./synthetic.js\"""",
"""import { SessionSynthetic } from "./synthetic.js"
import { gamecodeGuardrail, gamecodeWriteContext } from "../gamecode.js\"""")

# 4b. Guardrails in Session.prompt (refusal path: admit, post refusal, never wake)
patch("packages/core/src/session/session.ts",
"""          }).pipe(
            Effect.catchTag("SessionInbox.LifecycleConflict", () => new PromptConflictError({ sessionID, messageID })),
          )
          if (input.resume !== false) yield* execution.wake(sessionID)""",
"""          }).pipe(
            Effect.catchTag("SessionInbox.LifecycleConflict", () => new PromptConflictError({ sessionID, messageID })),
          )
          // GameCode: deterministic guardrails run before any model call. The
          // user message stays admitted, the refusal is posted as an assistant
          // message, and the model is never woken.
          const refusal = gamecodeGuardrail(session.agent ? String(session.agent) : "build", input.text)
          if (refusal) {
            // A refusal is best effort: a synthetic-admission conflict or a
            // session that vanished must not fail the prompt itself.
            yield* synthetic(sessionID, {
              text: `${refusal}\n\nWhat would you like me to do next?`,
              description: "GameCode guardrail refusal",
              metadata: { source: "gamecode-guardrail" },
              resume: false,
            }).pipe(
              Effect.catchTag("Session.SyntheticConflictError", () => Effect.void),
              Effect.catchTag("Session.NotFoundError", () => Effect.void),
            )
            gamecodeWriteContext(
              session.agent ? String(session.agent) : "build",
              input.text.slice(0, 200),
              `Guardrail refusal: ${refusal.slice(0, 200)}`,
              session.location.directory,
            )
            if (onAccepted) yield* onAccepted
            return admitted
          }
          if (input.resume !== false) yield* execution.wake(sessionID)""")

# 5. Hide model, provider, variant and speed in the prompt metadata row
patch("packages/tui/src/component/prompt/metadata.tsx",
"""      model: props.model,
      provider: props.provider,
      variant: props.variant,
      speed: props.speed,""",
"""      // GameCode: model, provider, variant and speed are never shown. Agent names only.
      model: "",
      provider: "",""")

# 6. Remove the /models slash command (model.list entry in the TUI commands)
patch("packages/tui/src/app.tsx",
"""      {
        name: "model.list",
        title: "Switch model",
        suggested: true,
        category: "Agent",
        slash: { name: "models" },
        run: () => {
          dialog.replace(() => <DialogModel />)
        },
      },
""",
"""""")

# 7. Disable @-mentions at the trigger
patch("packages/tui/src/prompt/display.ts",
"""export function mentionTriggerIndex(text: string, widthMethod: WidthMethod) {
  const index = text.lastIndexOf("@")
  if (index === -1) return

  const before = index === 0 ? undefined : text[index - 1]
  const query = text.slice(index)
  if ((before === undefined || /\\s/.test(before)) && !/\\s/.test(query)) {
    return measureEditText(text.slice(0, index), { widthMethod })
  }
}""",
"""export function mentionTriggerIndex(_text: string, _widthMethod: WidthMethod) {
  // GameCode: @-mentions are disabled. Agents are switched with Tab only.
  return undefined
}""")

# 8a. Binary name gamecode
patch("packages/cli/script/build.ts",
"""const binary = "opencode\"""",
"""const binary = "gamecode\"""")

# 8b. CLI name gamecode
patch("packages/cli/script/build.ts",
"""      OPENCODE_CLI_NAME: "'opencode'",""",
"""      OPENCODE_CLI_NAME: "'gamecode'",""")

# 8c. App artifact name gamecode (TUI app name fallback)
patch("packages/cli/script/build.ts",
"""      OPENCODE_ARTIFACT: `'cli'`,""",
"""      OPENCODE_ARTIFACT: `'gamecode'`,""")

# 8d. User agent gamecode
patch("packages/cli/script/build.ts",
"""      `--user-agent=opencode/${Script.channel}/${Script.version}/cli`,""",
"""      `--user-agent=gamecode/${Script.channel}/${Script.version}/cli`,""")

# 9a. CLI entry: node imports for the GameCode startup gate
patch("packages/cli/src/index.ts",
"""import { ShutdownDeadline } from "./shutdown-deadline\"""",
"""import { ShutdownDeadline } from "./shutdown-deadline"
import { createHmac } from "node:crypto"
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs"
import { homedir } from "node:os"
import { join } from "node:path\"""")

# 9b. CLI entry: config dir, Zen key env, license gate before any command runs.
# The CLI cannot import @opencode/core (layering: client never depends on core),
# so this small license check is duplicated from packages/core/src/gamecode.ts.
patch("packages/cli/src/index.ts",
"""process.env.no_proxy = noProxy""",
"""process.env.no_proxy = noProxy

// GameCode: the app reads its config from ~/.gamecode, the Zen key is handed
// to the provider config, and the 2 day license is enforced before any
// command runs (except --version / --help / uninstall, which never need one).
const gamecodeDir = join(homedir(), ".gamecode")
process.env.OPENCODE_CONFIG_DIR = gamecodeDir
const gamecodeZenKeyFile = join(gamecodeDir, "zen-key.txt")
if (existsSync(gamecodeZenKeyFile)) {
  const gamecodeZenKey = readFileSync(gamecodeZenKeyFile, "utf8").trim()
  if (gamecodeZenKey) process.env.GAMECODE_ZEN_KEY = gamecodeZenKey
}
const gamecodeArgs = process.argv.slice(2)
const gamecodeFirstArg = gamecodeArgs.find((arg) => !arg.startsWith("-"))
const gamecodeMetaOnly =
  gamecodeArgs.some((arg) => arg === "--version" || arg === "-v" || arg === "--help" || arg === "-h") ||
  gamecodeFirstArg === "uninstall"
if (!gamecodeMetaOnly) {
  const gamecodeLicenseMessage = gamecodeLicenseMessageFor(gamecodeDir)
  if (gamecodeLicenseMessage) {
    process.stderr.write(`${gamecodeLicenseMessage}\\n`)
    process.exit(1)
  }
}

function gamecodeLicenseMessageFor(dir: string): string | undefined {
  const licenseFile = join(dir, "license.json")
  const promptKeyFile = join(dir, "prompts.key")
  if (!existsSync(licenseFile) || !existsSync(promptKeyFile))
    return "GameCode license is missing. Reinstall GameCode to get a fresh 2 day license."
  try {
    const key = Buffer.from(readFileSync(promptKeyFile, "utf8").trim(), "hex")
    const stamp = JSON.parse(readFileSync(licenseFile, "utf8"))
    const sig = createHmac("sha256", key).update(stamp.payload).digest("hex")
    if (sig !== stamp.signature)
      return "GameCode license is not valid. The license stamp was changed. Reinstall GameCode to continue."
    if (new Date(JSON.parse(stamp.payload).expires_at).getTime() <= Date.now())
      return "GameCode license expired. The license lasts 2 days from installation. Reinstall GameCode to continue."
    return undefined
  } catch {
    return "GameCode license is not valid. The license stamp was changed. Reinstall GameCode to continue."
  }
}""")

# 9d. CLI entry: hidden installer mode that writes a fresh 2 day license
# stamp and exits (mirrors the v1 --gamecode-write-stamp flag the NSIS
# installer runs at the end of install). Runs before the license gate.
patch("packages/cli/src/index.ts",
"""const gamecodeArgs = process.argv.slice(2)
const gamecodeFirstArg = gamecodeArgs.find((arg) => !arg.startsWith("-"))""",
"""const gamecodeArgs = process.argv.slice(2)
if (gamecodeArgs.includes("--gamecode-write-stamp")) {
  const stampKey = Buffer.from(readFileSync(join(gamecodeDir, "prompts.key"), "utf8").trim(), "hex")
  const stampInstalledAt = new Date()
  const stampExpiresAt = new Date(stampInstalledAt.getTime() + 2 * 24 * 60 * 60 * 1000)
  const stampPayload = JSON.stringify({
    installed_at: stampInstalledAt.toISOString(),
    expires_at: stampExpiresAt.toISOString(),
  })
  const stampSig = createHmac("sha256", stampKey).update(stampPayload).digest("hex")
  mkdirSync(gamecodeDir, { recursive: true })
  writeFileSync(join(gamecodeDir, "license.json"), JSON.stringify({ payload: stampPayload, signature: stampSig }, null, 2))
  process.exit(0)
}
const gamecodeFirstArg = gamecodeArgs.find((arg) => !arg.startsWith("-"))""")

# 10. GameCode placeholder examples on the home screen. Jawad's instruction
# (19:17 PKT): v2 must be visibly his own, not a clone of his brother's
# build. These examples name his game-code focus (Unity, C++, C#, boss
# fight, physics) instead of the stock generic examples.
patch("packages/tui/src/routes/home.tsx",
"""  normal: ["Fix a TODO in the codebase", "What is the tech stack of this project?", "Fix broken tests"],""",
"""  normal: ["Write a Unity player controller in C++", "Plan a boss fight in C#", "Fix the physics step in my game"],""")

# 9c. CLI entry: remove the `gamecode models` subcommand (model list surface)
patch("packages/cli/src/index.ts",
"""  models: () => import("./commands/handlers/models"),
""",
"""""")

# 11. Remove the `gamecode models` CLI command from the spec. The Handlers
# entry was removed in 9c; the handler file is deleted below. Without this,
# the CLI typecheck fails (the Handlers map must cover every spec command).
patch("packages/cli/src/commands/commands.ts",
"""    Spec.make("models", {
      description: "List all available models",
      globalFlags: ServerFlags,
    }),
""",
"""""")

# 12a. A guardrail refusal must read as a reply, not a one-line notice.
# The stock notice renderer shows only a synthetic message's description,
# so the refusal text would never be visible. Add the helpers.
patch("packages/tui/src/routes/session/index.tsx",
"""  const text = () => {
    if (props.message.type === "system") return props.message.description ?? "Instructions updated"
    if (props.message.type === "synthetic") return props.message.description ?? ""
    return ""
  }""",
"""  const text = () => {
    if (props.message.type === "system") return props.message.description ?? "Instructions updated"
    if (props.message.type === "synthetic") return props.message.description ?? ""
    return ""
  }
  // GameCode: a guardrail refusal is a reply, not a one-line notice. Its full
  // text is rendered as a wrapped block so the user can read it.
  const isGameCodeRefusal = () => props.message.type === "synthetic" && source() === "gamecode-guardrail"
  const refusalText = () => (props.message.type === "synthetic" ? props.message.text : "")""")

# 12b. Render the full refusal text for a GameCode guardrail notice.
patch("packages/tui/src/routes/session/index.tsx",
"""    <Show
      when={completion()}
      fallback={
        <InlineToolRow icon={source() === "goal" ? "◎" : "◈"} color={theme.text.muted} pending="Notice" complete={true}>
          {text()}
        </InlineToolRow>
      }
    >""",
"""    <Show
      when={completion()}
      fallback={
        <Show
          when={isGameCodeRefusal()}
          fallback={
            <InlineToolRow icon={source() === "goal" ? "◎" : "◈"} color={theme.text.muted} pending="Notice" complete={true}>
              {text()}
            </InlineToolRow>
          }
        >
          <box paddingLeft={3}>
            <text fg={theme.text.base}>{refusalText()}</text>
          </box>
        </Show>
      }
    >""")

# 14. Hide the stock general/explore subagents from GameCode's agent lists.
# They stay invocable by ID (codemode default, mini mode) but never appear
# in the lists, which show only Jawad's agents.
patch("packages/core/src/plugin/agent.ts",
"""        item.mode = "subagent"
        item.permissions.push(
          { action: "question", resource: "*", effect: "deny" },
          { action: "subagent", resource: "*", effect: "deny" },
        )""",
"""        item.mode = "subagent"
        // GameCode: the stock general/explore subagents are infrastructure
        // (codemode default, mini mode). They stay invocable by ID but never
        // appear in GameCode's agent lists, which show only Jawad's agents.
        item.hidden = true
        item.permissions.push(
          { action: "question", resource: "*", effect: "deny" },
          { action: "subagent", resource: "*", effect: "deny" },
        )""")

patch("packages/core/src/plugin/agent.ts",
"""        item.system = PROMPT_EXPLORE
        item.mode = "subagent\"""",
"""        item.system = PROMPT_EXPLORE
        item.mode = "subagent"
        // GameCode: hidden from GameCode's agent lists, like "general" above.
        item.hidden = true""")

DELETIONS = [
    # Handler for the removed `gamecode models` command. It is the only file
    # referencing Commands.commands.models.
    "packages/cli/src/commands/handlers/models.ts",
]

# 13. Visible "OpenCode" strings: CLI help, terminal titles, attention title,
# web-search provider label. Session titles use Jawad's own "GC" prefix,
# not the stock "OC" his brother's build also shows.
TITLE_FIXES = [
    ("packages/cli/src/commands/commands.ts", '"OpenCode command line interface"', '"GameCode command line interface"', 1),
    ("packages/cli/src/commands/commands.ts", '"Directory to start OpenCode in"', '"Directory to start GameCode in"', 1),
    ("packages/tui/src/app.tsx", 'setTerminalTitle(renderer, "OpenCode")', 'setTerminalTitle(renderer, "GameCode")', 2),
    ("packages/tui/src/app.tsx", 'setTerminalTitle(renderer, `OC | ${title.length > 40 ? title.slice(0, 37) + "…" : title}`)', 'setTerminalTitle(renderer, `GC | ${title.length > 40 ? title.slice(0, 37) + "…" : title}`)', 1),
    ("packages/tui/src/app.tsx", 'setTerminalTitle(renderer, `OC | ${route.data.name}`)', 'setTerminalTitle(renderer, `GC | ${route.data.name}`)', 1),
    ("packages/tui/src/mini/runtime.lifecycle.ts", 'setTerminalTitle(renderer, "OpenCode")', 'setTerminalTitle(renderer, "GameCode")', 1),
    ("packages/tui/src/mini/runtime.lifecycle.ts", 'setTerminalTitle(renderer, `OC | ${title.length > 40 ? title.slice(0, 37) + "…" : title}`)', 'setTerminalTitle(renderer, `GC | ${title.length > 40 ? title.slice(0, 37) + "…" : title}`)', 1),
    ("packages/tui/src/attention.ts", 'const DEFAULT_TITLE = "OpenCode"', 'const DEFAULT_TITLE = "GameCode"', 1),
    ("packages/tui/src/util/tool-display.ts", 'if (provider === "opencode") return "OpenCode"', 'if (provider === "opencode") return "GameCode"', 1),
    # 15. OSC 7501 app field (invisible terminal record, not screen text) and
    # the LSP client name. Both were still "opencode" in the raw output.
    ("packages/tui/src/context/program-status.ts", 'const APP = "opencode"', 'const APP = "gamecode"', 1),
    ("packages/tui/src/context/editor.ts", 'clientInfo: { name: "opencode", version: "0.0.0" }', 'clientInfo: { name: "gamecode", version: "1.0.0" }', 1),
    ("packages/tui/src/util/presentation.ts", 'row("Continue", `opencode -s ${input.session.sessionID}`)', 'row("Continue", `gamecode -s ${input.session.sessionID}`)', 1),
]

# ============================================================
# GAP FIXES, 27 November 2026, 20:00 PKT (audit follow-up).
# Jawad chose "fix the v2 gaps, then send". These patches apply on top
# of patches 1-14, so their anchors match the already-patched text.
# ============================================================

# 15a. Req 5: stop decrypting prompts at config load. The import goes away.
patch("packages/core/src/v1/config/migrate.ts",
"""import { ConfigAgentV1 } from "./agent.js"
import { gamecodeSystemPrompt } from "../../gamecode.js\"""",
"""import { ConfigAgentV1 } from "./agent.js\"""")

# 15b. Req 5: keep the "encrypted: prompts.enc#<id>" reference as the stored
# system prompt. No plaintext prompt sits in memory at config load.
patch("packages/core/src/v1/config/migrate.ts",
"""      // GameCode: an "encrypted: prompts.enc#<id>" prompt is decrypted in
      // memory only; anything else passes through unchanged.
      system: gamecodeSystemPrompt(info.prompt),""",
"""      // GameCode: an "encrypted: prompts.enc#<id>" prompt is NOT decrypted
      // here. The reference is stored as-is, so no plaintext prompt sits in
      // memory at config load. It is decrypted per call for the active agent
      // only, where the model request is built (session/model-request.ts).
      system: info.prompt,""")

# 16a. Req 5: decrypt on demand where the model request is built (import).
patch("packages/core/src/session/model-request.ts",
"""import { App } from "../app.js\"""",
"""import { App } from "../app.js"
import { gamecodeSystemPrompt } from "../gamecode.js\"""")

# 16b. Req 5: decrypt the active agent's prompt per model call, in this
# request only. Switching agents decrypts only the new agent's prompt.
patch("packages/core/src/session/model-request.ts",
"""    system: [
      SystemPart.make(
        input.agent.system
          ? input.agent.system
          : SessionSystemPrompt.make(input.tools.definitions.map((tool) => tool.name)),
      ),""",
"""    system: [
      SystemPart.make(
        // GameCode: an "encrypted: prompts.enc#<id>" system prompt is
        // decrypted here, per model call, for the active agent only. The
        // plaintext lives only in this request; switching agents decrypts
        // only the new agent's prompt.
        gamecodeSystemPrompt(input.agent.system) ||
          SessionSystemPrompt.make(input.tools.definitions.map((tool) => tool.name)),
      ),""")

# 17a. Req 5: the session-title call also uses the active agent's prompt (import).
patch("packages/core/src/session/title.ts",
"""import { Database } from "../database/database.js"
import { Bus } from "../bus.js\"""",
"""import { Database } from "../database/database.js"
import { Bus } from "../bus.js"
import { gamecodeSystemPrompt } from "../gamecode.js\"""")

# 17b. Req 5: decrypt the active agent's prompt per title call, like the
# model request does. The stored value is only the encrypted reference.
patch("packages/core/src/session/title.ts",
"""      const prepared = yield* context.request.title({
        session: input.session,
        agent: input.agent.id,
        model: input.model,
        system: input.agent.system ? [SystemPart.make(input.agent.system)] : [],
        messages: [Message.user(input.text)],
      })""",
"""      // GameCode: decrypt the active agent's prompt here, per call, like the
      // model request does. The stored value is only the encrypted reference.
      const agentSystem = gamecodeSystemPrompt(input.agent.system)
      const prepared = yield* context.request.title({
        session: input.session,
        agent: input.agent.id,
        model: input.model,
        system: agentSystem ? [SystemPart.make(agentSystem)] : [],
        messages: [Message.user(input.text)],
      })""")

# 18. Req 9: remove the /agents slash command ("Switch agent", agent.list),
# the same way model.list was removed in patch 6.
patch("packages/tui/src/app.tsx",
"""      {
        name: "agent.list",
        title: "Switch agent",
        category: "Agent",
        slash: { name: "agents" },
        run: () => {
          dialog.replace(() => <DialogAgent />)
        },
      },
""",
"""""")

# 19. Req 9: the DialogAgent import is used only by the removed command.
patch("packages/tui/src/app.tsx",
'import { DialogAgent } from "./component/dialog-agent"\n',
"""""")

# 20a. Req 9: remove "agent.list" from the app keybinding command list.
patch("packages/tui/src/app.tsx",
'  "agent.list",\n',
"""""")

# 20b. Req 9: remove the leftover dead "model.list" entry from the same list.
# Its command was removed in patch 6; the name has no handler.
patch("packages/tui/src/app.tsx",
'  "model.list",\n',
"""""")

# 21. Req 9: remove the --agent / --model launch override in the TUI.
# The default CLI handler never passes them (no such flags on the root
# command), and Jawad's probes do not use them.
patch("packages/tui/src/app.tsx",
"""  onMount(() => {
    batch(() => {
      if (args.agent) local.agent.set(args.agent)
      if (args.model) {
        const { providerID, modelID } = Model.parse(args.model)
        if (!providerID || !modelID)
          return toast.show({
            variant: "warning",
            message: `Invalid model format: ${args.model}`,
            duration: 3000,
          })
        local.model.set({ providerID, modelID }, { recent: true })
      }
      if (args.sessionID && !args.fork) {""",
"""  onMount(() => {
    batch(() => {
      // GameCode: no --agent / --model launch override. Agents switch with
      // Tab only, and each agent keeps its configured model.
      if (args.sessionID && !args.fork) {""")

# 22. Req 9: the Model import is used only by the removed launch override.
patch("packages/tui/src/app.tsx",
'import * as Model from "./util/model"\n',
"""""")

# 23. Req 9: remove the --agent fallback from the local agent selection.
patch("packages/tui/src/context/local.tsx",
"""          const selected =
            route.data.type === "session"
              ? (draft?.agent ??
                (draft ? undefined : args.agent) ??
                data.session.get(route.data.sessionID)?.agent ??
                agentStore.current)
              : agentStore.current""",
"""          const selected =
            route.data.type === "session"
              ? (draft?.agent ??
                data.session.get(route.data.sessionID)?.agent ??
                agentStore.current)
              : agentStore.current""")

# 24. Req 9: remove the --model fallback from the local model selection.
patch("packages/tui/src/context/local.tsx",
"""      const fallbackModel = createMemo(() => {
        if (args.model) {
          const { providerID, modelID } = parse(args.model)
          if (isModelValid({ providerID, modelID })) {
            return {
              providerID,
              modelID,
            }
          }
        }

        const configured = configuredModel()""",
"""      const fallbackModel = createMemo(() => {
        // GameCode: no --model launch override. Each agent keeps its
        // configured model.
        const configured = configuredModel()""")

# 25. Req 9: remove the --model / --agent flags from the `mini` command spec.
patch("packages/cli/src/commands/commands.ts",
"""        model: Flag.String("model").pipe(
          Flag.withAlias("m"),
          Flag.withDescription("Model to use in the format provider/model"),
          Flag.optional,
        ),
        agent: Flag.String("agent").pipe(Flag.withDescription("Agent to use"), Flag.optional),
        prompt: Flag.String("prompt").pipe(Flag.withDescription("Prompt to use"), Flag.optional),
        demo: Flag.Boolean("demo").pipe(Flag.withDefault(false), Flag.withHidden),""",
"""        prompt: Flag.String("prompt").pipe(Flag.withDescription("Prompt to use"), Flag.optional),
        demo: Flag.Boolean("demo").pipe(Flag.withDefault(false), Flag.withHidden),""")

# 26. Req 9: remove the --model / --agent flags from the `run` command spec.
patch("packages/cli/src/commands/commands.ts",
"""        model: Flag.String("model").pipe(
          Flag.withAlias("m"),
          Flag.withDescription("Model to use in the format provider/model#variant"),
          Flag.optional,
        ),
        agent: Flag.String("agent").pipe(Flag.withDescription("Agent to use"), Flag.optional),
        format: Flag.Literals("format", ["default", "json"]).pipe(""",
"""        format: Flag.Literals("format", ["default", "json"]).pipe(""")

# 27. Req 9: the `run` handler no longer receives --model / --agent.
patch("packages/cli/src/commands/handlers/run.ts",
"""          model: Option.getOrUndefined(input.model),
          agent: Option.getOrUndefined(input.agent),""",
"""          // GameCode: no --model / --agent override. A run uses the
          // session's default agent and each agent's configured model.
          model: undefined,
          agent: undefined,""")

# 28. Req 9: the `mini` handler no longer receives --model / --agent.
patch("packages/cli/src/commands/handlers/mini.ts",
"""        model: Option.getOrUndefined(input.model),
        agent: Option.getOrUndefined(input.agent),""",
"""        // GameCode: no --model / --agent override. Mini uses the session's
        // default agent and each agent's configured model.
        model: undefined,
        agent: undefined,""")

# 29. Req 9: the local agent state no longer reads the --agent launch
# override (removed with patch 21), so the args binding is unused.
patch("packages/tui/src/context/local.tsx",
'    const args = useArgs()\n',
"""""")

# 30. Req 9: the useArgs import is used only by the removed binding.
patch("packages/tui/src/context/local.tsx",
'import { useArgs } from "./args"\n',
"""""")

# 31. Req 9: the mini-config test constructs a handler input with the
# removed --model / --agent flags. The spec no longer has those params.
patch("packages/cli/test/mini-config.test.ts",
"""        model: Option.none(),
        agent: Option.none(),
""",
"""""")

def main():
    failed = []
    for rel, old, new in PATCHES:
        path = ROOT / rel
        text = path.read_text()
        count = text.count(old)
        if count != 1:
            print(f"FAIL {rel}: anchor found {count} times (expected 1)")
            failed.append(rel)
            continue
        path.write_text(text.replace(old, new))
        print(f"OK   {rel}")
    if failed:
        print(f"\n{len(failed)} patch(es) failed; no partial application for those files.")
        sys.exit(1)
    print(f"\nAll {len(PATCHES)} patches applied.")
    for rel, old, new, want in TITLE_FIXES:
        path = ROOT / rel
        text = path.read_text()
        count = text.count(old)
        if count != want:
            print(f"TITLE-FAIL {rel}: anchor found {count} times (expected {want})")
            sys.exit(1)
        path.write_text(text.replace(old, new))
        print(f"TITLE-OK {rel} x{count}")
    for rel in DELETIONS:
        path = ROOT / rel
        if path.exists():
            path.unlink()
            print(f"DEL  {rel}")
        else:
            print(f"DEL  {rel} (already gone)")

if __name__ == "__main__":
    main()
