# Demo for GameCode

All screenshots are 1280 by 720, fullscreen terminal only, no taskbar, desktop, or icons. They are renders of actual terminal output captured from fresh sessions of the compiled GameCode binary on 27 November 2026. No model or provider name appears in any screenshot. The agent name ResearchScout was used instead of a provider name for the outside provider subagent.

## Screenshots

- 00-version.png: gamecode 1.0.0
- 01-license-missing.png: license missing message
- 02-license-expired.png: license expired message
- 03-no-key.png: no key, only Build and Plan listed
- 04-with-key.png: with a key, all 13 agents listed. This capture used a test key file, test-key-for-demo-only, only to show the gated agent list. No live model call was made with that test key. A real Zen key from Jawad is needed for live model calls.
- 05-mcp.png: Context7 connected, GitHub not connected, sign in needed
- 06-guardrail-weather.png: weather question refused
- 07-guardrail-python.png: Python request refused, C++ or C# offered
- 08-guardrail-plan.png: BuildPlanner edit and build request refused in plain words
- 09-tui-build.png: interactive TUI, current agent Build
- 10-tui-plan.png: interactive TUI, Tab switched to Plan
- 11-tui-build-again.png: interactive TUI, Tab switched back to Build
- 12-tui-guardrail.png: interactive TUI, weather question refused, with what to do next
- 13-tui-unity-withkey.png: interactive TUI with a test key, Tab switched to UnityGameplay
- 14-tui-unreal-withkey.png: interactive TUI with a test key, Tab switched to UnityHelper

## Video

demo-video.mp4, 63.30 seconds, 466,233 bytes, SHA256 cf8281eb0316c49524450d551a11551e0531304ef7e6242a2c4c2257f38349ee, 1280 by 720, 10 fps, 633 frames. This is a real recording of the compiled GameCode binary in use, made 27 November 2026 with demo/record_video.py driving the binary in a terminal and capturing the screen 10 times a second. It is not a slideshow. It shows, in order: license missing, license expired, key gating with only Build and Plan, all 13 agents with Tab switching through every named agent, a weather question refused live, a Python request refused live with C++ or C# offered, a BuildPlanner edit and build request refused live, live MCP status with Context7 connected and GitHub not connected, and the version line. The with-key scenes used a test key file only to show the gated agent list, and the expired license scene used a locally signed expired stamp. No live model call is shown, because no live model call succeeded on 27 November 2026: the Zen free quota was exhausted and the OpenRouter free endpoint returned service errors. The refusals shown happen before any model call, so they are unaffected. Frames were checked against the captures, and no model or provider name appears in any frame.

## Captures

demo/captures/ holds the exact terminal text used to render each screenshot, so the screenshots can be checked against the real output.
