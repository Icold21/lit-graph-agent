"""Screen-record the live LitGraphAgent CLI demo into an MP4.

Launches docs/kp3/demo_live.ps1 in a maximized terminal, captures the desktop
with ffmpeg gdigrab, then crops the title bar and taskbar and scales to 720p.

Run from the repository root::

    python docs/kp3/make_live_video.py
"""

from __future__ import annotations

import ctypes
import os
import subprocess
import tempfile
import time
from pathlib import Path

import imageio_ffmpeg

HERE = Path(__file__).resolve().parent
OUTPUT = HERE / "video" / "kp3_demo_live.mp4"
SCRIPT = HERE / "demo_live.ps1"
WINDOW_TITLE = "LitGraphAgentDemo"


def focus_window(title: str, timeout: float = 15.0) -> int:
    """Bring the demo console window to the foreground so gdigrab sees it."""
    user32 = ctypes.windll.user32
    deadline = time.time() + timeout
    hwnd = 0
    while time.time() < deadline:
        hwnd = user32.FindWindowW(None, title)
        if hwnd:
            break
        time.sleep(0.1)
    if not hwnd:
        raise SystemExit(f"Demo window {title!r} did not appear")
    time.sleep(0.6)  # let Windows Terminal finish its initial layout
    rect = (ctypes.c_long * 4)()
    for _ in range(8):
        user32.ShowWindow(hwnd, 3)  # SW_MAXIMIZE
        user32.SetWindowPos(hwnd, -1, 0, 0, 0, 0, 0x0003)  # topmost
        user32.SetForegroundWindow(hwnd)
        time.sleep(0.35)
        user32.GetWindowRect(hwnd, rect)
        if rect[2] - rect[0] >= 1900 and rect[3] - rect[1] >= 1000:
            break
    time.sleep(0.4)
    return hwnd


def wait_for(path: Path, timeout: float = 180.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if path.exists():
            return True
        time.sleep(0.1)
    return False


def main() -> int:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="kp3_live_"))
    start_file = tmp / "start.flag"
    done_file = tmp / "done.flag"
    raw = tmp / "raw.mp4"
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    title = f"{WINDOW_TITLE}_{os.getpid()}"
    # Close leftover demo terminals from earlier runs so they cannot steal
    # the foreground or confuse the window lookup.
    user32 = ctypes.windll.user32
    old = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def collect(h, _):
        if user32.IsWindowVisible(h):
            buf = ctypes.create_unicode_buffer(256)
            user32.GetWindowTextW(h, buf, 256)
            if buf.value.startswith(WINDOW_TITLE):
                old.append(h)
        return True

    user32.EnumWindows(collect, 0)
    for h in old:
        user32.PostMessageW(h, 0x0010, 0, 0)  # WM_CLOSE
    time.sleep(0.3)

    command = [
        "powershell.exe",
        "-NoProfile",
        "-WindowStyle",
        "Maximized",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(SCRIPT),
        "-Title",
        title,
        "-StartFile",
        str(start_file),
        "-DoneFile",
        str(done_file),
    ]
    # CREATE_NEW_CONSOLE gives the demo its own visible Windows Terminal tab
    # even when this script itself is started from a hidden console.
    shell = subprocess.Popen(command, creationflags=0x00000010)
    focus_window(title)

    recorder = subprocess.Popen(
        [
            ffmpeg,
            "-y",
            "-loglevel",
            "error",
            "-f",
            "gdigrab",
            "-framerate",
            "30",
            "-draw_mouse",
            "0",
            "-i",
            "desktop",
            "-c:v",
            "libx264",
            "-preset",
            "ultrafast",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            str(raw),
        ],
        stdin=subprocess.PIPE,
    )
    assert recorder.stdin is not None
    time.sleep(0.8)
    start_file.write_text("go", encoding="utf-8")

    if not wait_for(done_file):
        recorder.stdin.write(b"q")
        recorder.stdin.flush()
        recorder.wait(timeout=15)
        shell.terminate()
        raise SystemExit("Live demo did not finish in time")
    time.sleep(2.3)
    recorder.stdin.write(b"q")
    recorder.stdin.flush()
    recorder.wait(timeout=20)
    if shell.poll() is None:
        shell.terminate()

    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(raw),
            "-vf",
            "crop=1920:996:0:36,scale=1280:664:flags=lanczos,pad=1280:720:0:28:color=0x0c0c0c",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "22",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(OUTPUT),
        ],
        check=True,
    )
    print(f"Wrote {OUTPUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
