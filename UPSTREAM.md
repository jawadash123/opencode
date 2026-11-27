# Upstream fork reference

GameCode is based on a fork of https://github.com/anomalyco/opencode
Upstream commit at the time of this build: 2b8f912, branch dev, 27 November 2026
Upstream version: 2.4.1, package.json in the upstream repository

The upstream source was cloned to work/src/opencode-upstream on this VM
for reference. It is not vendored into this repository, because it is
311 MB. The GameCode implementation in this repository is a standalone
compiled binary built with Bun, implementing the GameCode agent surface,
using OpenCode Zen as the model provider, and using the OpenCode
configuration format in opencode.json.

To push this branch to a fork: fork https://github.com/anomalyco/opencode
to jawadash123 in a browser, then push this branch as gamecode.
