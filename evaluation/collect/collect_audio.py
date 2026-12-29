"""Record labelled speech for ASR evaluation (WER/CER).

Each sentence is shown on screen, then recorded for a fixed duration and saved
as 16 kHz mono WAV. The manifest is:

    audio,transcript,split

Run with the application stopped so it does not hold the microphone:

    python evaluation/collect/collect_audio.py --participant p01 --session s1
"""

from __future__ import annotations

import argparse
import csv
import time
import wave
from pathlib import Path

import cv2
import pyaudio

FONT = cv2.FONT_HERSHEY_SIMPLEX
WHITE = (245, 245, 245)
GREY = (150, 160, 170)
ACCENT = (120, 200, 255)
BLACK = (18, 20, 24)

SENTENCES = [
    "The examination will begin in five minutes and the room must remain quiet.",
    "Please keep your student identification card visible on the desk.",
    "Candidates should read each question carefully before writing an answer.",
    "The time remaining will be announced at thirty and ten minutes.",
    "Mobile phones and smart watches must be switched off during the test.",
    "Raise your hand if you need additional paper from the invigilator.",
    "Answers must be written in blue or black ink only.",
    "No candidate may leave the examination hall before the first hour.",
    "The invigilator will collect all answer scripts at the end of the session.",
    "Students requiring extra time should report to the examination office.",
    "Please check that your name and registration number are correct.",
    "Academic integrity is expected from every candidate during this examination.",
]


def wrap(text, width=44):
    words = text.split()
    lines, line = [], ""
    for word in words:
        if len(line) + len(word) + 1 > width:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    if line:
        lines.append(line)
    return lines


def draw(frame, title, lines, footer, colour=ACCENT):
    canvas = cv2.flip(frame, 1)
    h, w = canvas.shape[:2]
    overlay = canvas.copy()
    cv2.rectangle(overlay, (0, 0), (w, 96), BLACK, -1)
    cv2.rectangle(overlay, (0, h - 190), (w, h), BLACK, -1)
    canvas = cv2.addWeighted(overlay, 0.72, canvas, 0.28, 0)
    size = cv2.getTextSize(title, FONT, 1.1, 3)[0]
    cv2.putText(canvas, title, ((w - size[0]) // 2, 56),
                FONT, 1.1, colour, 3, cv2.LINE_AA)
    y = h - 150
    for line in lines:
        size = cv2.getTextSize(line, FONT, 0.62, 2)[0]
        cv2.putText(canvas, line, ((w - size[0]) // 2, y),
                    FONT, 0.62, WHITE, 2, cv2.LINE_AA)
        y += 28
    if footer:
        cv2.putText(canvas, footer, (24, h - 20), FONT, 0.52, WHITE, 1, cv2.LINE_AA)
    return canvas


def wait(cap, seconds, title, lines, footer, colour=ACCENT):
    end = time.time() + seconds
    while time.time() < end:
        ok, frame = cap.read()
        if not ok:
            continue
        remaining = max(0.0, end - time.time())
        cv2.imshow("Speech capture", draw(
            frame, title, lines, f"{footer}  ·  {remaining:0.1f}s", colour))
        if cv2.waitKey(15) & 0xFF == 27:
            return False
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--participant", default="p01")
    parser.add_argument("--session", default="s1")
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--seconds", type=float, default=6.0)
    parser.add_argument("--limit", type=int, default=0, help="0 = all sentences")
    parser.add_argument("--out", type=Path, default=Path("evaluation/datasets/audio"))
    parser.add_argument("--manifest", type=Path,
                        default=Path("evaluation/annotations/audio.csv"))
    args = parser.parse_args()

    session_dir = args.out / f"{args.participant}_{args.session}"
    session_dir.mkdir(parents=True, exist_ok=True)
    args.manifest.parent.mkdir(parents=True, exist_ok=True)

    cap = cv2.VideoCapture(args.camera, cv2.CAP_DSHOW)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    if not cap.isOpened():
        raise SystemExit("Camera did not open (the cue window needs it). Close the app.")

    cv2.namedWindow("Speech capture", cv2.WINDOW_NORMAL)
    cv2.setWindowProperty("Speech capture", cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)

    rate, chunk, channels = 16000, 1024, 1
    audio = pyaudio.PyAudio()

    sentences = SENTENCES[: args.limit] if args.limit else SENTENCES
    rows = []

    ok, frame = cap.read()
    if ok:
        cv2.imshow("Speech capture", draw(
            frame, "SPEECH CAPTURE",
            ["Read each sentence naturally.", "Quiet room, normal speaking volume."],
            "SPACE or any key to start  ·  ESC to cancel"))
        cv2.waitKey(0)

    for index, sentence in enumerate(sentences, 1):
        name = f"sentence_{index:02d}.wav"
        lines = wrap(sentence)
        if not wait(cap, 3.0, f"SENTENCE {index}/{len(sentences)}", lines,
                    "Get ready"):
            break

        stream = audio.open(format=pyaudio.paInt16, channels=channels,
                            rate=rate, input=True, frames_per_buffer=chunk)
        frames = []
        start = time.time()
        while time.time() - start < args.seconds:
            frames.append(stream.read(chunk, exception_on_overflow=False))
            elapsed = time.time() - start
            cv2.imshow("Speech capture", draw(
                cap.read()[1] if cap.isOpened() else frame,
                "RECORDING", lines,
                f"{args.seconds - elapsed:0.1f}s remaining", (120, 120, 255)))
            if cv2.waitKey(1) & 0xFF == 27:
                break
        stream.stop_stream()
        stream.close()

        path = session_dir / name
        with wave.open(str(path), "wb") as wav:
            wav.setnchannels(channels)
            wav.setsampwidth(audio.get_sample_size(pyaudio.paInt16))
            wav.setframerate(rate)
            wav.writeframes(b"".join(frames))

        rows.append([f"{args.participant}_{args.session}/{name}", sentence, "test"])
        print(f"{name}: {len(frames) * chunk / rate:0.1f}s")

        if not wait(cap, 1.5, "SAVED", ["Next sentence follows"], f"{name}"):
            break

    audio.terminate()
    cap.release()
    cv2.destroyAllWindows()

    with open(args.manifest, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["audio", "transcript", "split"])
        writer.writerows(rows)

    print(f"\nmanifest: {args.manifest}")
    print(f"audio:    {session_dir}")
    print("Next: python evaluation/scripts/eval_audio.py "
          f"--manifest {args.manifest}")


if __name__ == "__main__":
    main()
