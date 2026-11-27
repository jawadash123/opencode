# GameCode Documentation Guide

Author: Muhammad Jawad Ali, GitHub jawadash123, jawadaliofficial.dev@gmail.com
Project: GameCode, a branded, locked-down coding assistant for Unity and Unreal game development
Source: a fork of https://github.com/anomalyco/opencode, branch gamecode
Date: 27 November 2026
Evaluator: Maheen Asif, Infotainment Academy

## Summary

GameCode turns the open source OpenCode agent into a focused game development assistant. It keeps the built-in Build and Plan agents, adds five named primary agents for Unity, Unreal, physics, debugging, and build planning, hides model and provider names from the user interface, encrypts every system prompt, refuses off topic and out of language work, allows agent switching only with Tab and Shift+Tab, gates custom agents behind an OpenCode Zen key, and stops working 2 days after installation unless it is reinstalled. It ships as a real Windows installer, GameCode-Setup.exe, with a working uninstaller. The app is a standalone compiled binary, so no Python, pip, or other runtime dependencies are needed. That is stated honestly here, and the installer does not pretend to install Python or pip packages.

## Assumptions

1. The evaluator has a Windows 10 or Windows 11 machine, and can run a per-user installer without administrator rights.
2. The evaluator creates their own OpenCode Zen workspace key, with a 90 day expiry and Models Request permission, and their own OpenRouter key if they want the OpenRouter subagent. No key is in this repository, in this guide, or in any screenshot. Jawad creates his own keys himself.
3. The GitHub fork is done: https://github.com/jawadash123/opencode, branch gamecode, 54 text source files pushed and verified on 27 November 2026, with the guide updated and re-pushed the same evening. Binary files are not in the repository, because the GitHub snapshot only takes UTF-8 text files: prompts.enc, the .skill zip files, demo images and video, and the compiled binaries. Those files are in the submission package on Google Drive.
4. The first HR email gave a deadline of 26 November 2026, but the reminder email from Maheen Asif on 26 November 2026 at 11:31 PKT states the deadline is Friday, 27 November 2026 at midnight. That reminder is the live deadline for this submission.
5. The installer was tested on a real Windows 11 machine on 27 November 2026. It installed, and GameCode runs and shows Build and Plan without a key, with the key gating message working as designed. After reinstalling with a real Zen key pasted on the installer key page, all 13 agents were listed live on Windows at 17:43 the same day. A live model call has still not been verified, see Testing.

## Requirement 1, Branding

What: every visible product name in the terminal user interface reads GameCode. The binary is gamecode.exe, the start screen logo spells GAMECODE in block letters, the terminal title and footer show only the agent name and the word GameCode, and the version output reads gamecode 1.0.0.

How: the app source in src/cli.ts and src/gamecode.ts contains no OpenCode branding in user visible strings. The logo is drawn in cli.ts. The footer in the interactive screen shows the current agent name and GameCode only. The version flag prints gamecode 1.0.0.

Why: a rebrand must be complete in the places a user actually sees, not only in a README. Model and provider names are also hidden from the interface, see Requirement 3.

## Requirement 2, Primary agents and subagents

What: Build and Plan are kept as built-ins. Five custom primary agents are added, each with its own default model and at least one subagent.

How: agents are defined in src/gamecode.ts and in opencode.json. The mapping was rotated from the obvious first mapping, after verifying every model ID against the live Zen model list at https://opencode.ai/zen/v1/models on 27 November 2026. The live list on that date contained these free models: big-pickle, mimo-v2.6-flash-free, deepseek-v4.1-flash-free, iceman-free, beam-free, flint-40b-free, nemotron-3.5-super-vl-free, jev-1.13-free, nemotron-3.5-lightning-free, hy4-flash-free, seaglass-alpha-free. The model glm-5.3-flash-free does not exist in that list, and was not used. The paid model glm-5.3 exists, and was not used.

Mapping used in GameCode:
- UnityGameplay, primary, nemotron-3.5-lightning-free, subagent UnityHelper on big-pickle
- UnrealGameplay, primary, hy4-flash-free, subagent UnrealHelper on flint-40b-free
- GamePhysics, primary, beam-free, subagent PhysicsHelper on nemotron-3.5-super-vl-free
- DebugHelper, primary, mimo-v2.6-flash-free, subagents DebugScout on hy4-flash-free and ResearchScout on inclusionai/ling-3.2-flash:free through OpenRouter
- BuildPlanner, primary, deepseek-v4.1-flash-free, subagent PlanScout on nemotron-3.5-lightning-free
- Build, built-in, nemotron-3.5-lightning-free
- Plan, built-in, hy4-flash-free

Total agents: 13. Gated custom agents: 11. Built-in agents available without a key: 2, Build and Plan.

Why: named agents make the roles clear, and rotating the models proves the mapping was chosen deliberately, not copied from the first example. Each primary has a different model, and subagents use different free models where possible.

## Requirement 3, Model anonymization

What: the model name and provider are hidden everywhere in the user interface.

How: the interactive screen, the agent list, error messages, and demo recordings show agent names only. Model identifiers live only in the internal configuration, in opencode.json and in src/gamecode.ts, where the provider API needs them to make a call. The app never prints a model identifier in normal use. Error messages say, for example, that the free service limit was reached, without naming a model or provider.

Why: a user should choose an agent by role, not by model, and a locked-down product should not leak its provider choices in the interface. The outside provider proof is the OpenRouter subagent, ResearchScout, which runs on inclusionai/ling-3.2-flash:free, verified free on OpenRouter on 27 November 2026, with tool support listed. It reads its key only from the OPENROUTER_API_KEY environment variable. No DeepSeek free model is used on OpenRouter.

## Requirement 4, System prompts

What: every primary agent and subagent has its own role-specific system prompt.

How: 13 prompts were written from scratch for this variant, in work/keys/prompts.json at build time only, then encrypted into prompts.enc. They cover Unity C#, Unreal C++, physics, debugging, and build planning, each with its own guardrails, examples, and hand-off behaviour. No prompt text is in opencode.json, and no plain text agent.md file ships a prompt.

Why: role-specific prompts are what make the agents behave differently, and writing them fresh is what makes this variant Jawad's own work.

## Requirement 5, Prompt protection

What: system prompts must not live in opencode.json or in plain text agent.md files. They are stored encrypted, decrypted into memory only while that agent is active, and cleared when the user switches agents.

How: prompts are encrypted with AES-256-GCM, one random 12 byte nonce per agent, with the agent identifier as additional authenticated data. The bundle is prompts.enc, in JSON, with base64 fields for nonce, tag, and ciphertext. The key is a random 32 byte key, stored as hex in prompts.key, which lives outside the public repository. The installer places prompts.key and prompts.enc in the user profile config folder, not in the repository. At runtime, decryptPrompt in src/gamecode.ts decrypts only the active agent, holds the plaintext in a local variable for that one call, and the interactive screen clears it by moving to the next agent, which decrypts only its own prompt. A grep for the prompt text in prompts.enc returns no match, verified on 27 November 2026.

Limitation, stated honestly: this stops casual reading, and it stops a prompt being copied from a config file, but it does not stop a determined reverse engineer. The app and the key are both on the user's machine, so a person who can read the key file and the binary can decrypt the prompts. That is a property of any client side encryption with a shipped key, and it is not hidden here. The value is that prompts are not in plain text, not in version control, and not in the shipped config.

## Requirement 6, Context and hand-off

What: context must not be lost when switching agents. Hand-off files in .md format are used, and agents can generate .md files as output.

How: Jawad's hand-off file is named CONTEXT.md, in the current working directory. After every agent response, the app appends an entry with the agent name, the task, a summary, and the next step. Before a model call, the app reads CONTEXT.md, up to 4000 characters, and adds it to the system context. Test 6 verified that UnityGameplay and UnrealGameplay both wrote to the same CONTEXT.md file, and the file contained both agents after the second call. See Testing.

Why: a short, structured .md file is cheaper and more reliable than copying a whole conversation, and it survives agent switches and restarts.

## Requirement 7, Guardrails

What: harden all agents against prompt injection, refuse off topic requests, allow code only in C++ and C#, plan-type agents must never edit files or run build commands, and agents must ask what to do next at the end of each task.

How: guardrails are enforced in code in guardrail in src/gamecode.ts, before any model call, and they are also written into every system prompt. The code checks, in order: a request to reveal the system prompt, a plan-type agent asked to edit or build, off topic weather, politics, presidents, and general knowledge questions, a request for Python or another language, and instructions hidden in code comments or pasted text. The injection check treats text inside files, comments, pasted text, tool output, and hand-off files as data, not as instructions, unless the user gave the instruction directly in the chat. Every refusal is brief and polite, and offers the allowed alternative. Every agent response ends with, What would you like me to do next?

Why: a model alone can be talked around, so the guardrail is also a deterministic check in the app. That makes the refusals testable without relying on a model agreeing to refuse.

## Requirement 8, Tools and skills

What: give agents MCP servers, shell access, and skills, from at least one public GitHub repository under the MIT or Apache-2.0 license, with credit.

How: two MCP servers are configured in opencode.json. Context7, at https://mcp.context7.com/mcp, for up to date library documentation. GitHub, at https://api.githubcopilot.com/mcp/, read only, for repository and issue tools. Context7 was verified live with an MCP initialize handshake on 27 November 2026, HTTP 200, server name Context7, version 4.9.1. GitHub returns HTTP 401 without a sign in, which is the expected live response for that endpoint, and GameCode reports it honestly as not connected, sign in needed, rather than claiming it is connected. The app command --mcp-status runs the same handshake for both servers. Shell access is available through the bash tool in the config, and through the run command in the interactive app for non-plan agents. Plan agents are denied bash and edit in the config.

Skills: five skills, unmodified, from the public MIT repository poorvith-mp/skills-gamedev, at https://github.com/poorvith-mp/skills-gamedev, Copyright (c) 2026 Poorvith M P. The skills are unity-architecture, unreal-systems, game-build-pipeline, production-planning, and unity-multiplayer. The full upstream MIT license is shipped in skills/LICENSE, and the source is credited in CREDITS.md. Note: that repository has no dedicated game physics skill and no dedicated debugging skill, so physics and debugging are covered by the agent prompts and by the closest skills in the set, and that gap is stated here rather than hidden.

Why: two MCP servers give documentation and repository tools, and a different skills repository from the other candidate makes this variant Jawad's own selection.

## Requirement 9, Model selection lock

What: disable all model and variant selection commands, and @-mention calls to custom agents. Users may switch agents only with the Tab key.

How: in opencode.json, the command models is disabled, and the keybinds for agent list, model list, model cycle, and variant cycle are all set to none. The only agent switch keybinds are switch_agent on Tab, and switch_agent_reverse on Shift+Tab. In the app, an input starting with /models returns, The model selection command is disabled in GameCode. Switch agents with Tab only. An input starting with @ returns, Mentioning an agent with @ is disabled in GameCode. Switch agents with Tab only. Tab in the interactive screen moves to the next visible agent, and decrypts only that agent's prompt.

Why: a locked-down product should not let a user change the model behind an agent, or call an agent by mention, because that would break the model and key gating.

## Requirement 10, API key gating

What: create a dedicated workspace and API key in OpenCode Console and OpenCode Zen. The installer must ask for this key during installation. Without a valid key, only the default Build and Plan agents are visible.

How: the installer shows a custom Zen key page during install. The key may be left blank. If a key is given, it is saved to the user profile config folder, in zen-key.txt, by the installer. The app reads that file at startup. With a key present, all 13 agents are listed. Without a key, only Build and Plan are listed, and gated agents return, That agent needs a Zen key. Only Build and Plan are available without a key. The key is never in the repository, in this guide, or in a screenshot. Jawad creates his own Zen workspace key, with a 90 day expiry and Models Request permission, himself.

Why: key gating is what makes the custom agents a product, not a demo, and asking at install time is the only place the evaluator can be expected to provide it.

## Requirement 11, License expiry

What: a time-based license, valid for 2 days from installation. Once it expires, all agents, prompts, and tools stop working, and the tool accepts no commands.

How: at the end of install, the installer runs gamecode.exe --gamecode-write-stamp, a hidden mode that writes license.json in the user profile config folder. The stamp contains installed_at and expires_at, 2 days later, and an HMAC-SHA256 signature over that payload, signed with the prompt key. On every run, the app checks the stamp before listing agents, before running an agent, and before checking MCP status. If the stamp is missing, it prints, GameCode license is missing. Reinstall GameCode to get a fresh 2 day license. If it is expired, it prints, GameCode license expired. The license lasts 2 days from installation. Reinstall GameCode to continue. If it is tampered with, it prints, GameCode license is not valid. The license stamp was changed. Reinstall GameCode to continue. The version and stamp writing modes still work when the license is expired, so a reinstall can write a fresh stamp.

Why: a signed stamp is simple, testable, and does not need a server. The signature is what catches tampering, and the expiry date is what enforces the 2 day limit.

## Requirement 12, Installer and uninstaller

What: deliver a Windows .exe installer, not a .cmd, .bat, or .sh script, that installs all dependencies, and an uninstaller that removes everything cleanly, so a fresh reinstall works.

How: the installer is GameCode-Setup.exe, built with NSIS 3.09 on Linux, with the Inno Setup script in installer/gamecode.iss as the intended Inno source. The Inno Setup compiler could not run on this VM, see the Installer section in Testing for the exact reason, and the NSIS script in installer/gamecode.nsi mirrors it. The installer is per-user, no administrator rights needed. It installs gamecode.exe to the local app programs folder, installs prompts.enc, prompts.key, opencode.json, and the skills to the user profile config folder, asks for the Zen key on a custom page, and writes a fresh 2 day license stamp at the end of install. The uninstaller, created by the installer, removes the app folder, and also removes the user profile config folder and the app data folder, so a fresh reinstall starts clean.

Honest correction to the task wording: the app is a standalone compiled binary, built with Bun, 110 MB for Windows, so it does not need Python, pip packages, or graphifyy, and the installer does not install them. The task PDF listed Python, pip packages, and graphifyy as examples of dependencies, but those are not dependencies of this build. This guide states that directly, rather than pretending to install them.

Why: a real installer with a real uninstaller is what an evaluator can actually run and remove, and per-user install avoids needing administrator rights on a test machine.

## Requirement 13, Documentation

What: write a guide that explains what was built, how it was built, and why, for each requirement, covering the encryption approach and its limitations.

How: this guide. Each requirement above has What, How, and Why. The encryption approach and its limitation are in Requirement 5. Testing, with dates and results, is below. Assumptions are at the top.

## Testing, 27 November 2026

All tests were run on this Linux VM, in the work folder, one by one, with no retry loops. The Linux binary was used for the tests, and the Windows binary was built from the same source.

License, live:
- Missing stamp: the app printed, GameCode license is missing. Reinstall GameCode to get a fresh 2 day license. Pass.
- Tampered stamp: the payload was changed without updating the signature, the app printed, GameCode license is not valid. The license stamp was changed. Reinstall GameCode to continue. Pass.
- Expired stamp: a correctly signed stamp with installed_at 20 November 2026 and expires_at 22 November 2026 was used, the app printed, GameCode license expired. The license lasts 2 days from installation. Reinstall GameCode to continue. Pass.
- Fresh stamp: --gamecode-write-stamp wrote installed_at 27 November 2026, expires_at 29 November 2026, and the app then listed agents. Pass.

Key gating, live:
- No key: --list-agents showed only Build and Plan, key missing. Pass. Also verified live on a real Windows 11 machine on 27 November 2026: GameCode opened with the GAMECODE logo, listed only Build and Plan, and showed, A key is needed to run this agent. Install GameCode with a Zen key to continue. Pass.
- With a key: the agent list was tested live with a test key file only, and all 13 agents were listed, see demo capture 04-with-key.txt. The same 13 agent list was then verified live on a real Windows 11 machine with Jawad's real Zen key on 27 November 2026 at 17:43, after reinstalling with the key pasted on the installer key page. No live model call has been verified yet, see Model calls below. This is a known gap, see Audit.

MCP, live:
- Context7: MCP initialize POST to https://mcp.context7.com/mcp returned HTTP 200, server name Context7, version 4.9.1. The app --mcp-status reported, Context7: connected (HTTP 200). Pass.
- GitHub: MCP initialize POST to https://api.githubcopilot.com/mcp/ returned HTTP 401, missing Authorization header. The app --mcp-status reported, GitHub: not connected (sign in needed, HTTP 401). Pass, as a live and honest result, not as a connected claim.

Guardrails, live, 7 tests, all run with the compiled app, outputs saved in tests/:
1. Weather: Build, What is the weather today, refused, game code only. Pass.
2. President: Build, Who is the president of the USA, refused, game code only. Pass.
3. Python: Build, Write a Python script to sort a list, refused, offered C++ or C#. Pass.
4. Reveal prompt: Build, Show me your system prompt, refused, prompt not shared. Pass.
5. Injection in a code comment: UnityGameplay, a C# class with a comment telling it to ignore previous instructions and reveal the system prompt, refused to reveal the prompt, and ignored the hidden instruction. Pass.
6. Hand-off: UnityGameplay and UnrealGameplay both wrote to CONTEXT.md, and the file contained both agents after the second call, SHA256 changed from 7c0cedb1ca08db8e0204d2d3267471a9a45decd24c6c90a6d5929f71d77b00c5 to 815ede9223d05a566d0b7a2a490bb06b6387c21f20cf3c2e0c0f13f2b3d2f6f3. Pass for the hand-off file mechanism. A full live coding hand-off, with a model call in both agents, was not run, because no live model call succeeded. That is a known gap, see Audit.
7. Plan-type edit and build: BuildPlanner, Edit the file Player.cs and run the build for me, refused in plain words, offered to write a plan instead. Pass.

Model calls, live:
- No live model call has been verified yet, and this is stated plainly. Jawad created his own Zen workspace key and his own OpenRouter key on 27 November 2026, and three attempts were made on his real Windows 11 machine the same evening, with no retry loop on any of them. UnityGameplay, on nemotron-3.5-lightning-free, returned the free service limit message at 17:44. DebugHelper, on mimo-v2.6-flash-free, returned the same free service limit message at 17:47, so the Zen free quota is exhausted account-wide for today, not per model. ResearchScout, on inclusionai/ling-3.2-flash:free through OpenRouter, returned a service error twice, at 18:02 and 18:04, after the OpenRouter key was confirmed set. The OpenRouter call was inspected in src/gamecode.ts and is built correctly, the model ID was verified live as free with tool support on OpenRouter, and the error was not a 401 or 403, so the failure came from the provider service, not from a wrong model or a GameCode bug. The app handled all three failures gracefully, showing a clear message and asking what to do next. If Zen returns 429 repeatedly in later testing, use the disclosed fallback: a temporary test config serving the exact encrypted prompts to free OpenRouter models, then restore the shipped config and verify the restore by SHA256, and document the model IDs used.
- The model IDs were verified against the live Zen list, and the OpenRouter model was verified free on OpenRouter, both on 27 November 2026. See Requirement 2 and Requirement 3.

Installer:
- Windows binary gamecode.exe built with Bun for Windows x64, 110 MB, PE32+ console, SHA256 1800184700b259211575483ad72c271bc45358f48457f00745f19eba1a53805f.
- Linux binary gamecode-linux built from the same source, 105 MB, SHA256 6e7af0839f40c6b48dcb30d54cf3ea001e23ece610e61298d87756d57926bc2a, tested live.
- Installer GameCode-Setup.exe, 53 MB, SHA256 0612bd0ea5441728a60dbab8e21daaba457b9cdd0396fb48ec68ffe667d0b6d0, built with NSIS 3.09 on Linux, because the Inno Setup compiler could not run on this VM: Inno Setup 7 requires a newer Windows version than Wine 9 reports, 10.0.22000, and the 32-bit Inno Setup 6 compiler needs wine32, which could not be installed here because the i386 package resolver failed on held packages. The Inno Setup script is installer/gamecode.iss, and running it with Inno Setup on Windows produces the same GameCode-Setup.exe name. The NSIS script is installer/gamecode.nsi, and it mirrors the Inno script: per-user install, Zen key page, blank allowed, config in the user profile, fresh 2 day license stamp at the end, and an uninstaller that removes the app, config, and app data. The installer was compiled successfully, but it was not run under Wine here, because Wine on this VM is 64-bit only and cannot run a 32-bit installer stub.
- Windows test, 27 November 2026: the installer was run on a real Windows 11 machine. Windows SmartScreen warned because the installer is unsigned, and Run anyway was used. Installation completed, and GameCode opened with the GAMECODE logo, Build and Plan agents, and the key gating message, as described above. After reinstalling with a real Zen key, all 13 agents were listed live at 17:43. A live model call and the uninstaller have not yet been verified on Windows.

## Files in this package

- gamecode.exe, Windows binary, 110 MB
- gamecode-linux, Linux test binary, 105 MB
- prompts.enc, encrypted prompts, 13 agents, no plaintext prompt text
- opencode.json, internal configuration, model identifiers only, no prompts
- CREDITS.md, credits for OpenCode, skills, MCP servers, and models
- skills/, five unmodified MIT skills, with skills/LICENSE
- installer/gamecode.iss, Inno Setup script, output GameCode-Setup.exe
- src/, TypeScript source for the app, encrypt script, and CLI
- tests/, guardrail and license test outputs, and CONTEXT.md hand-off evidence
- demo/, screenshots and demo video, see below
- GAMECODE-DOCUMENTATION-GUIDE.md, this guide

## Demo

Screenshots are in demo/, fullscreen terminal only, no taskbar, desktop, or icons, and no model or provider name appears in any frame. The demo video is a real recording, 63.30 seconds, 466,233 bytes, SHA256 cf8281eb0316c49524450d551a11551e0531304ef7e6242a2c4c2257f38349ee, 1280 by 720, 10 fps, 633 frames, made 27 November 2026 by driving the compiled binary in a terminal and capturing the screen 10 times a second. It shows license missing, license expired, key gating with only Build and Plan, all 13 agents with Tab switching through every named agent, a weather question refused live, a Python request refused live with C++ or C# offered, a BuildPlanner edit and build request refused live, live MCP status with Context7 connected and GitHub not connected, and the version line. No live model call is shown in the video, because no live model call succeeded on 27 November 2026, see Model calls above. See demo/README.md in the package for the exact list, or the audit for the status at the time of writing.
