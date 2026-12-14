"""Screen-record the live LitGraphAgent CLI demo into an MP4.

Launches docs/kp3/demo_live.ps1 in a maximized terminal, captures the desktop
with ffmpeg gdigrab, then crops the title bar and taskbar and scales to 720p.

Run from the repository root::

    python docs/kp3/make_live_video.py
"""

from __future__ import annotations

import subprocess
import tempfile
import time
from pathlib import Path

import imageio_ffmpeg

HERE = Path(__file__).resolve().parent
OUTPUT = HERE / "video" / "kp3_demo_live.mp4"
SCRIPT = HERE / "demo_live.ps1"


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

    command = [
        "powershell.exe",
        "-NoProfile",
        "-WindowStyle",
        "Maximized",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(SCRIPT),
        "-StartFile",
        str(start_file),
        "-DoneFile",
        str(done_file),
    ]
    shell = subprocess.Popen(command)
    time.sleep(1.5)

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
