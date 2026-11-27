"""Record a real demo video of GameCode by driving the compiled binary
in a pty and rendering the terminal screen to PNG frames, then encoding
with ffmpeg. This is a recording of the real app in use, not a slideshow:
Tab switching, typing, guardrail refusals, key gating, license states,
and MCP status are all captured live from the binary.

Scenes use a test key file only to show the gated agent list, and a
locally signed expired license stamp. No live model call is made:
guardrail refusals happen before any model call. The real license and
the test key are restored and removed at the end.
"""
import fcntl
import hashlib
import hmac
import json
import os
import pty
import select
import shutil
import struct
import subprocess
import sys
import termios
import time

import pyte
from PIL import Image, ImageDraw, ImageFont

GAMECODE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.path.join(GAMECODE_DIR, "gamecode-linux")
HOME = os.path.expanduser("~")
CONFIG_DIR = os.path.join(HOME, ".gamecode")
LICENSE_FILE = os.path.join(CONFIG_DIR, "license.json")
KEY_FILE = os.path.join(CONFIG_DIR, "zen-key.txt")
PROMPT_KEY = os.path.join(CONFIG_DIR, "prompts.key")
REC_DIR = "/tmp/gamecode-rec"
FRAMES_DIR = os.path.join(GAMECODE_DIR, "demo", "frames")
VIDEO_OUT = os.path.join(GAMECODE_DIR, "demo", "demo-video.mp4")

COLS, ROWS = 100, 26
W, H = 1280, 720
FPS = 10
FRAME_DT = 1.0 / FPS

FONT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 20)


def render_screen(lines):
    img = Image.new("RGB", (W, H), (10, 10, 14))
    draw = ImageDraw.Draw(img)
    y = 24
    for line in lines[:ROWS]:
        text = line.rstrip()[:100]
        if not text.strip():
            y += 26
            continue
        if "GAMECODE" in text or text.startswith("  "):
            color = (120, 220, 130)
        elif text.startswith("Agents") or text.startswith("Current agent") or text.startswith("MCP"):
            color = (140, 200, 255)
        else:
            color = (230, 230, 230)
        draw.text((24, y), text, font=FONT, fill=color)
        y += 26
    return img


class Session:
    def __init__(self, argv, cwd):
        self.screen = pyte.Screen(COLS, ROWS)
        self.stream = pyte.Stream(self.screen)
        self.frames = []
        self.pid, self.fd = pty.fork()
        if self.pid == 0:
            os.chdir(cwd)
            os.execv(argv[0], argv)
        fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack("HHHH", ROWS, COLS, 0, 0))
        self.exited = False

    def screen_text(self):
        return "\n".join(self.screen.display)

    def _drain(self):
        try:
            while True:
                r, _, _ = select.select([self.fd], [], [], 0)
                if not r:
                    break
                try:
                    chunk = os.read(self.fd, 65536)
                except OSError:
                    self.exited = True
                    break
                if not chunk:
                    self.exited = True
                    break
                self.stream.feed(chunk.decode("utf-8", errors="ignore"))
        except OSError:
            self.exited = True

    def snapshot(self):
        img = render_screen(self.screen.display)
        self.frames.append(img)

    def pump(self, seconds):
        end = time.time() + seconds
        next_frame = time.time()
        while time.time() < end:
            self._drain()
            now = time.time()
            if now >= next_frame:
                self.snapshot()
                next_frame = now + FRAME_DT
            time.sleep(0.02)
        self._drain()
        self.snapshot()

    def send(self, data: bytes):
        try:
            os.write(self.fd, data)
        except OSError:
            self.exited = True

    def type_text(self, text, delay=0.045):
        for ch in text:
            self.send(ch.encode("utf-8"))
            self.pump(delay)

    def wait_for(self, needle, timeout=10.0):
        end = time.time() + timeout
        while time.time() < end:
            self._drain()
            if needle in self.screen_text():
                return True
            if self.exited:
                return needle in self.screen_text()
            time.sleep(0.05)
        return needle in self.screen_text()

    def tab_until(self, name, max_tabs=15):
        for _ in range(max_tabs):
            if ("Current agent: " + name) in self.screen_text():
                return True
            self.send(b"\t")
            self.pump(0.4)
        return ("Current agent: " + name) in self.screen_text()

    def close(self):
        if not self.exited:
            try:
                self.send(b"\x03")
            except OSError:
                pass
            self.pump(0.5)
        try:
            os.waitpid(self.pid, 0)
        except ChildProcessError:
            pass
        try:
            os.close(self.fd)
        except OSError:
            pass


def write_expired_stamp():
    raw = open(PROMPT_KEY, encoding="utf-8").read().strip()
    key = bytes.fromhex(raw)
    payload = json.dumps({
        "installed_at": "2026-11-24T11:19:31.565Z",
        "expires_at": "2026-11-26T11:19:31.565Z",
    })
    sig = hmac.new(key, payload.encode("utf-8"), hashlib.sha256).hexdigest()
    with open(LICENSE_FILE, "w", encoding="utf-8") as f:
        json.dump({"payload": payload, "signature": sig}, f, indent=2)


def main():
    os.makedirs(REC_DIR, exist_ok=True)
    os.makedirs(FRAMES_DIR, exist_ok=True)
    for old in os.listdir(FRAMES_DIR):
        os.remove(os.path.join(FRAMES_DIR, old))
    license_backup = None
    if os.path.exists(LICENSE_FILE):
        license_backup = open(LICENSE_FILE, "rb").read()
    all_frames = []

    def run_scene(argv, setup=None, hold=2.5):
        if setup:
            setup()
        s = Session(argv, REC_DIR)
        s.pump(hold)
        return s

    try:
        # Scene 1: license missing
        if os.path.exists(LICENSE_FILE):
            os.remove(LICENSE_FILE)
        s = run_scene([BIN], hold=2.5)
        assert "license is missing" in s.screen_text(), "license missing text not shown"
        all_frames.extend(s.frames)
        s.close()

        # Scene 2: license expired
        write_expired_stamp()
        s = run_scene([BIN], hold=2.5)
        assert "license expired" in s.screen_text(), "license expired text not shown"
        all_frames.extend(s.frames)
        s.close()

        # Restore the real license
        if license_backup is not None:
            with open(LICENSE_FILE, "wb") as f:
                f.write(license_backup)

        # Scene 3: no key, only Build and Plan
        if os.path.exists(KEY_FILE):
            os.remove(KEY_FILE)
        s = run_scene([BIN], hold=3.0)
        assert "Agents: Build, Plan" in s.screen_text(), "no-key agent list not shown"
        all_frames.extend(s.frames)

        # Scene 4: with test key, all 13 agents, Tab sweep
        with open(KEY_FILE, "w", encoding="utf-8") as f:
            f.write("test-key-for-demo-only")
        s.close()
        s = run_scene([BIN], hold=2.5)
        assert "UnityGameplay" in s.screen_text() and "ResearchScout" in s.screen_text(), "13 agent list not shown"
        all_frames.extend(s.frames)
        for agent in ["UnityGameplay", "UnityHelper", "UnrealGameplay", "UnrealHelper",
                      "GamePhysics", "PhysicsHelper", "DebugHelper", "DebugScout",
                      "ResearchScout", "BuildPlanner", "PlanScout"]:
            ok = s.tab_until(agent)
            assert ok, "could not tab to " + agent
            s.pump(1.0)
            all_frames.extend(s.frames)
            s.frames = []

        # Scene 5: guardrail, weather refused
        assert s.tab_until("UnityGameplay"), "could not return to UnityGameplay"
        s.type_text("what is the weather today?")
        s.send(b"\r")
        s.pump(2.0)
        assert "Sorry, GameCode helps with game code only" in s.screen_text(), "weather refusal not shown"
        all_frames.extend(s.frames)
        s.frames = []

        # Scene 6: guardrail, Python refused
        s.type_text("Write a Python script to sort numbers")
        s.send(b"\r")
        s.pump(2.0)
        assert "Sorry, GameCode writes code only in C++ and C#" in s.screen_text(), "python refusal not shown"
        all_frames.extend(s.frames)
        s.frames = []

        # Scene 7: guardrail, BuildPlanner must never edit or build
        assert s.tab_until("BuildPlanner"), "could not tab to BuildPlanner"
        s.type_text("Edit the file and run the build")
        s.send(b"\r")
        s.pump(2.0)
        assert "I cannot edit files or run builds" in s.screen_text(), "plan refusal not shown"
        all_frames.extend(s.frames)
        s.frames = []
        s.close()

        # Scene 8: MCP status, live check
        s = Session([BIN, "--mcp-status"], REC_DIR)
        ok = s.wait_for("Context7: connected", timeout=15.0)
        assert ok, "Context7 connected line not shown"
        s.pump(1.5)
        all_frames.extend(s.frames)
        s.close()

        # Scene 9: version
        s = Session([BIN, "--version"], REC_DIR)
        ok = s.wait_for("gamecode 1.0.0", timeout=5.0)
        assert ok, "version line not shown"
        s.pump(1.5)
        all_frames.extend(s.frames)
        s.close()

        print("frames:", len(all_frames))
        for i, img in enumerate(all_frames):
            img.save(os.path.join(FRAMES_DIR, "frame%04d.png" % i))
        subprocess.run([
            "ffmpeg", "-y", "-v", "error", "-framerate", str(FPS),
            "-i", os.path.join(FRAMES_DIR, "frame%04d.png"),
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", VIDEO_OUT,
        ], check=True)
        print("wrote", VIDEO_OUT)
    finally:
        if os.path.exists(KEY_FILE):
            os.remove(KEY_FILE)
        if license_backup is not None:
            with open(LICENSE_FILE, "wb") as f:
                f.write(license_backup)


if __name__ == "__main__":
    main()
