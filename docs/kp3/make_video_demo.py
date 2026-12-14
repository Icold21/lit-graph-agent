"""Render the KP3 video demo from committed assets and real command output.

Requires Windows SAPI (Microsoft Irina voice) and imageio-ffmpeg. Output:
docs/kp3/video/kp3_demo.mp4

Run from the repository root::

    python docs/kp3/make_video_demo.py
"""

from __future__ import annotations

import math
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Callable, List, Sequence

import imageio_ffmpeg
import pymupdf
import win32com.client
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PDF = HERE / "kp3_presentation.pdf"
OUTPUT = HERE / "video" / "kp3_demo.mp4"

W, H, FPS = 1280, 720, 30
PAPER = "#f6f6f4"
INK = "#0f172a"
MUTED = "#475569"
SOFT = "#64748b"
TEAL = "#0d9488"
GREEN = "#059669"
BLUE = "#2563eb"
PURPLE = "#7c3aed"
BORDER = "#cbd5e1"
TERMINAL_BG = "#0d1117"
TERMINAL_BAR = "#161b22"
TERM_TEXT = "#c9d1d9"
TERM_DIM = "#94a3b8"

FONT_REG = r"C:\Windows\Fonts\segoeui.ttf"
FONT_BOLD = r"C:\Windows\Fonts\segoeuib.ttf"
FONT_MONO = r"C:\Windows\Fonts\consola.ttf"
FONT_MONO_BOLD = r"C:\Windows\Fonts\consolab.ttf"


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size=size)


def paper() -> Image.Image:
    return Image.new("RGB", (W, H), PAPER)


def render_slide(index: int) -> Image.Image:
    document = pymupdf.open(PDF)
    page = document[index]
    pixmap = page.get_pixmap(dpi=160)
    image = Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples)
    document.close()
    return image.resize((W, H), Image.Resampling.LANCZOS)


def synth(text: str, output: Path) -> None:
    voice = win32com.client.Dispatch("SAPI.SpVoice")
    tokens = voice.GetVoices()
    for index in range(tokens.Count):
        description = tokens.Item(index).GetDescription()
        if "Irina" in description or "Russian" in description:
            voice.Voice = tokens.Item(index)
            break
    voice.Rate = 1
    stream = win32com.client.Dispatch("SAPI.SpFileStream")
    stream.Open(str(output), 3)
    voice.AudioOutputStream = stream
    voice.Speak(text)
    stream.Close()


def wav_params(path: Path) -> wave._wave_params:
    with wave.open(str(path), "rb") as handle:
        return handle.getparams()


def wav_frames(path: Path) -> bytes:
    with wave.open(str(path), "rb") as handle:
        return handle.readframes(handle.getnframes())


def terminal_scene(
    title: str,
    command: str,
    output_lines: Sequence[tuple[str, str]],
    chips: Sequence[tuple[str, str]] = (),
) -> Callable[[float, float], Image.Image]:
    base = paper()
    draw0 = ImageDraw.Draw(base)
    draw0.text((78, 52), "ДЕМО", font=font(FONT_BOLD, 18), fill=TEAL)
    draw0.text((76, 80), title, font=font(FONT_BOLD, 42), fill=INK)

    title_font = font(FONT_BOLD, 42)
    if draw0.textlength(title, font=title_font) > W - 152:
        draw0.text((76, 84), title, font=font(FONT_BOLD, 34), fill=INK)

    draw0.rounded_rectangle((76, 168, W - 76, 602), radius=18, fill=TERMINAL_BG)
    draw0.rounded_rectangle((76, 168, W - 76, 212), radius=18, fill=TERMINAL_BAR)
    for index, color in enumerate(("#ff5f56", "#ffbd2e", "#27c93f")):
        x = 100 + index * 22
        draw0.ellipse((x, 183, x + 13, 196), fill=color)
    draw0.text((188, 182), "terminal — demo", font=font(FONT_REG, 15), fill=TERM_DIM)

    if chips:
        x = 80
        for text, color in chips:
            chip_font = font(FONT_BOLD, 19)
            width = int(draw0.textlength(text, font=chip_font)) + 38
            draw0.rounded_rectangle((x, 632, x + width, 678), radius=14, fill="#ffffff", outline=color, width=2)
            draw0.text((x + 19, 643), text, font=chip_font, fill=color)
            x += width + 16

    body = base.copy()
    draw = ImageDraw.Draw(body)
    mono = font(FONT_MONO, 21)
    mono_bold = font(FONT_MONO_BOLD, 21)
    line_height = 31
    x0, y0 = 108, 236

    def render(t: float, duration: float) -> Image.Image:
        frame = base.copy()
        d = ImageDraw.Draw(frame)
        typed = command[: min(len(command), int(max(0.0, t - 0.35) / 0.045))]
        cursor = "▌" if int(t * 2.2) % 2 == 0 else ""
        d.text((x0, y0), "$ " + typed + cursor, font=mono, fill="#e2e8f0")
        reveal = max(0.0, (t - (0.35 + len(command) * 0.045 + 0.45)) / 0.28)
        count = min(len(output_lines), int(reveal))
        for index in range(count):
            text, color = output_lines[index]
            d.text((x0, y0 + line_height * (index + 1)), text, font=mono, fill=color)
        if count < len(output_lines):
            line_x = x0 + int(d.textlength("$ " + typed, font=mono)) + 8
            d.rectangle((line_x, y0 + 3, line_x + 11, y0 + 24), fill="#3fb950")
        return frame

    return render


def closing_scene() -> Callable[[float, float], Image.Image]:
    base = paper()
    draw = ImageDraw.Draw(base)
    draw.text((80, 62), "КП3 · ДЕМО", font=font(FONT_BOLD, 18), fill=TEAL)
    draw.text((76, 112), "LitGraphAgent", font=font(FONT_BOLD, 64), fill=INK)
    draw.text(
        (82, 206),
        "Тема и требования → проверенные источники → граф концептов → библиография",
        font=font(FONT_REG, 24),
        fill=INK,
    )

    chips = [
        ("80 тестов", GREEN, "#ecfdf5"),
        ("19 тем LitGraph-E2E", PURPLE, "#f5f3ff"),
        ("0 ошибок QA", TEAL, "#f0fdfa"),
    ]
    x = 82
    for text, accent, pale in chips:
        chip_font = font(FONT_BOLD, 23)
        width = int(draw.textlength(text, font=chip_font)) + 48
        draw.rounded_rectangle((x, 280, x + width, 344), radius=16, fill=pale, outline=accent, width=2)
        draw.text((x + 24, 294), text, font=chip_font, fill=accent)
        x += width + 18

    draw.line((82, 396, W - 82, 396), fill=BORDER, width=2)
    draw.text((82, 430), "РЕПОЗИТОРИЙ", font=font(FONT_BOLD, 15), fill=SOFT)
    draw.text((82, 460), "github.com/Icold21/lit-graph-agent", font=font(FONT_BOLD, 24), fill=INK)
    draw.text((820, 430), "ОТЧЁТ", font=font(FONT_BOLD, 15), fill=SOFT)
    draw.text((820, 460), "docs/kp3/KP3_REPORT.md", font=font(FONT_BOLD, 20), fill=INK)
    draw.text((820, 505), "RUNBOOK: docs/kp3/RUNBOOK.md", font=font(FONT_REG, 19), fill=MUTED)
    draw.text((82, 560), "Спасибо.", font=font(FONT_BOLD, 32), fill=INK)
    draw.text((82, 608), "Готовы ответить на вопросы.", font=font(FONT_REG, 21), fill=MUTED)
    return lambda t, duration: base.copy()


def build() -> Path:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="kp3_video_"))

    slides = {index: render_slide(index) for index in (0, 3, 4, 5)}
    scenes = [
        (
            "ЛитГраф Эйджент превращает тему и требования в готовый граф знаний для Обсидиана: проверенные источники, концепты, связи и библиографию.",
            lambda t, d: slides[0].copy(),
            0.6,
        ),
        (
            "Внутри — пять агентов на ЛэнгГрафе. Лид оркестрирует, Ретривал ищет и чистит источники, Промпт валидирует и синтезирует, Граф пишет хранилище, а кью-эй проверяет ссылки и целостность.",
            lambda t, d: slides[3].copy(),
            0.6,
        ),
        (
            "Проверим существующее хранилище одной командой. Контроль качества не находит ни одной ошибки: пятьдесят семь концептов, сто восемнадцать связей, восемь источников и ноль битых ссылок.",
            terminal_scene(
                "CLI проверяет реальный vault",
                "litgraph --check --id transformer_circuits",
                [
                    ("Vault: vaults/transformer_circuits", TERM_DIM),
                    ("Summary: 0 errors, 0 warnings", "#3fb950"),
                    ("  concepts=57  links=118  notes=68  sources=8", TERM_TEXT),
                    ("  unresolved_links=0  orphans=0", TERM_TEXT),
                ],
            ),
            0.7,
        ),
        (
            "Это реальное хранилище, а не макет. Слева концепты, справа источники, каждое ребро — настоящая вики-ссылка из Markdown-заметки. Всё открывается и правится в Обсидиане.",
            lambda t, d: slides[4].copy(),
            0.6,
        ),
        (
            "Качество измерено на полном пайплайне: ЛитГраф И-ту-И на девятнадцати темах. Пи-эт пять — 0,484, эн-ди-си-джи — 0,459, контент Эф-один — 0,508, контроль качества — единица. Бенчмарк Сайерк остаётся базовой линией.",
            lambda t, d: slides[5].copy(),
            0.7,
        ),
        (
            "Главное — воспроизводимость. В репозитории лежат фикстура и сырые предсказания, а верификатор заново считает все числа и падает при расхождении. Сейчас — пасс без вызова модели. Плюс восемьдесят тестов и непрерывная интеграция.",
            terminal_scene(
                "Верификатор пересчитывает метрики",
                "python benchmarks/verify_metrics.py --bootstrap 5000",
                [
                    ("SciERC concepts_content_relaxed  0.6287 == 0.6287  OK", TERM_TEXT),
                    ("E2E topics: 19", TERM_TEXT),
                    ("E2E retrieval and selection: recomputed from ids + qrels", TERM_TEXT),
                    ("E2E extraction: re-pooled from per-paper counts", TERM_TEXT),
                    ("E2E bootstrap: 5000 resamples, seed=42", TERM_TEXT),
                    ("PASS: every committed metric matches an independent recomputation.", "#3fb950"),
                ],
                chips=[("80 passed", GREEN), ("ruff: All checks passed", INK), ("CI 3.10–3.13", TEAL)],
            ),
            0.8,
        ),
        (
            "Восемьдесят тестов, ЛитГраф И-ту-И на девятнадцати темах и ноль ошибок контроля качества. Репозиторий, отчёт и ранбук — в материалах КП3. Спасибо.",
            closing_scene(),
            0.8,
        ),
    ]

    audio_paths: List[Path] = []
    for index, (narration, _, _) in enumerate(scenes):
        path = tmp / f"scene_{index}.wav"
        synth(narration, path)
        audio_paths.append(path)

    params = wav_params(audio_paths[0])
    rate = params.framerate
    sample_width = params.sampwidth
    channels = params.nchannels
    frame_size = sample_width * channels

    scene_durations: List[float] = []
    for path, (_, _, pad) in zip(audio_paths, scenes):
        with wave.open(str(path), "rb") as handle:
            audio_seconds = handle.getnframes() / handle.getframerate()
        frames = math.ceil((audio_seconds + pad) * FPS)
        scene_durations.append(frames / FPS)

    silent = tmp / "silent.mp4"
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    encoder = subprocess.Popen(
        [
            ffmpeg,
            "-y",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{W}x{H}",
            "-r",
            str(FPS),
            "-i",
            "-",
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "21",
            "-pix_fmt",
            "yuv420p",
            str(silent),
        ],
        stdin=subprocess.PIPE,
    )
    assert encoder.stdin is not None

    backdrop = paper()
    audio_file = tmp / "narration.wav"
    with wave.open(str(audio_file), "wb") as combined:
        combined.setnchannels(channels)
        combined.setsampwidth(sample_width)
        combined.setframerate(rate)

        for (narration, renderer, _), duration, wav_path in zip(scenes, scene_durations, audio_paths):
            total_frames = int(round(duration * FPS))
            fade_seconds = 0.35
            for frame_index in range(total_frames):
                t = frame_index / FPS
                frame = renderer(t, duration)
                alpha = min(1.0, t / fade_seconds, max(0.0, (duration - t) / fade_seconds))
                if alpha < 0.999:
                    frame = Image.blend(backdrop, frame, max(0.0, alpha))
                encoder.stdin.write(frame.convert("RGB").tobytes())
            combined.writeframes(wav_frames(wav_path))
            needed = int(round(duration * rate)) - wave.open(str(wav_path), "rb").getnframes()
            if needed > 0:
                combined.writeframes(b"\x00" * (needed * frame_size))

    encoder.stdin.close()
    if encoder.wait() != 0:
        raise SystemExit("ffmpeg video encoding failed")

    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(silent),
            "-i",
            str(audio_file),
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-shortest",
            "-movflags",
            "+faststart",
            str(OUTPUT),
        ],
        check=True,
    )
    print(f"Wrote {OUTPUT} ({sum(scene_durations):.1f} s)")
    return OUTPUT


if __name__ == "__main__":
    build()
