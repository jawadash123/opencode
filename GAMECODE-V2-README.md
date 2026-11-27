# GameCode v2, source and reproduction

This branch holds the files that turn the stock OpenCode fork into
GameCode v2, Jawad's variant with the full stock OpenCode terminal
interface (session tabs, side panel, input box, live stats), his own
named agents, his own prompts and models, CONTEXT.md hand-off, and the
GameCode-Setup.exe installer.

## What is here

- `apply-patches.py`: the patch record, 45 patches, that turns stock
  OpenCode 2.4.1 into GameCode v2. Run it once from the repository root
  with `python3 apply-patches.py`. Each patch fails unless its anchor
  matches exactly once, so it cannot be run twice on the same tree.
- `packages/core/src/gamecode.ts`: the new GameCode module (prompt
  decrypt, guardrails, license check, key check, CONTEXT.md writer).
  It is added by the patch record, not by hand.
- `GAMECODE-DOCUMENTATION-GUIDE.md`: the full documentation guide,
  one What, How, and Why per requirement, with Testing and honest gaps.
- `installer/gamecode.nsi`: the NSIS installer script that builds
  GameCode-Setup.exe.
- This file.

## How to reproduce v2 from the fork

1. Fork anomalyco/opencode and check out the same upstream commit
   v2 was built from (OpenCode 2.4.1).
2. Copy the files on this branch into the fork at the same paths.
3. Run `python3 apply-patches.py` once from the repository root.
4. Run `bun install`, then `bun typecheck` in packages/core,
   packages/tui, and packages/cli.
5. Build with `OPENCODE_VERSION=2.4.1 bun run script/build.ts
   --single --skip-install --skip-web-ui` from packages/cli, then
   build the Windows binary with OPENCODE_TARGET=windows-x64.
   The version must be 2.4.1, the true upstream version: Zen's free
   tier refuses clients older than OpenCode 1.18.0, so a 1.0.0
   client cannot make any free-tier model call.
6. Build the installer with makensis from installer/gamecode.nsi.

## What is not here, on purpose

- `prompts.enc` and `prompts.key` are not in the repository. The
  prompts are encrypted and the key lives outside version control.
  The installer places them in the user profile config folder.
- No API key is in the repository, in the guide, or in any file here.
  Jawad creates his own OpenCode Zen key and his own OpenRouter key.
- `node_modules`, build outputs, and binaries are not in the
  repository. They are produced by the build steps above.

## How v2 differs from the other candidate

Named primary agents (UnityGameplay, UnrealGameplay, GamePhysics,
DebugHelper, BuildPlanner) instead of Agent1 to Agent5, prompts
written from scratch, a rotated free Zen model mapping, a different
free OpenRouter model for ResearchScout, Context7 plus GitHub MCP,
a different skills selection, the CONTEXT.md hand-off file, the
GameCode-Setup.exe installer name, and Jawad's own license wording.
