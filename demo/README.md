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

demo-video.mp4, 79.97 seconds, 467 KB, 15 screenshots, 5 seconds each, in the order above. Frames were checked against the captures, and no model or provider name appears in any frame.

## Captures

demo/captures/ holds the exact terminal text used to render each screenshot, so the screenshots can be checked against the real output.
