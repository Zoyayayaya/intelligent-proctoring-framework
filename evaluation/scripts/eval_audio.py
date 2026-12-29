"""Evaluate ASR transcripts with WER/CER from a labelled manifest.

Manifest schema:
    audio,transcript,split

- audio: path to a WAV file (16 kHz mono recommended)
- transcript: human reference transcript
- split: train | validation | test

The application does not implement a silence/noise/speech acoustic classifier,
so no 3-class metrics are produced. VAD would require timestamped audio and
boundary labels; that is reported as unsupported, not approximated.

Run:
    python evaluation/scripts/eval_audio.py \
        --manifest evaluation/annotations/audio.csv \
        --out evaluation/results/audio
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from eval_common import REPO_ROOT, require_file, read_csv, write_csv, write_json, write_status  # noqa: E402


def normalise(text: str) -> list[str]:
    return re.findall(r"[a-z0-9']+", (text or "").lower())


def levenshtein(reference: list[str], hypothesis: list[str]) -> int:
    if not reference:
        return len(hypothesis)
    previous = list(range(len(hypothesis) + 1))
    for i, ref_token in enumerate(reference, start=1):
        current = [i]
        for j, hyp_token in enumerate(hypothesis, start=1):
            cost = 0 if ref_token == hyp_token else 1
            current.append(min(
                previous[j] + 1,
                current[j - 1] + 1,
                previous[j - 1] + cost,
            ))
        previous = current
    return previous[-1]


def character_tokens(text: str) -> list[str]:
    return list((text or "").replace(" ", ""))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--out", type=Path, default=REPO_ROOT / "evaluation" / "results" / "audio")
    parser.add_argument("--split", default="test")
    parser.add_argument("--engine", choices=("google", "sphinx"), default="google")
    args = parser.parse_args()

    manifest = require_file(args.manifest, "audio manifest CSV")
    rows = [row for row in read_csv(manifest) if row.get("split") == args.split]
    if not rows:
        raise SystemExit(f"No rows for split={args.split!r}")

    try:
        import speech_recognition as sr
    except ImportError:
        raise SystemExit("SpeechRecognition is required for audio evaluation")

    recognizer = sr.Recognizer()
    results = []
    total_ref_words = total_word_errors = 0
    total_ref_chars = total_char_errors = 0

    for row in rows:
        audio_path = Path(row["audio"])
        if not audio_path.is_absolute():
            audio_path = Path("evaluation") / "datasets" / "audio" / audio_path
        if not audio_path.exists():
            results.append({**row, "hypothesis": "", "wer": "", "cer": "", "error": "audio_missing"})
            continue
        try:
            with sr.AudioFile(str(audio_path)) as source:
                audio = recognizer.record(source)
            if args.engine == "google":
                hypothesis = recognizer.recognize_google(audio)
            else:
                hypothesis = recognizer.recognize_sphinx(audio)
        except Exception as exc:  # network/recogniser failures are data, not metrics
            results.append({**row, "hypothesis": "", "wer": "", "cer": "", "error": str(exc)[:200]})
            continue

        reference = normalise(row["transcript"])
        predicted = normalise(hypothesis)
        word_errors = levenshtein(reference, predicted)
        ref_chars = character_tokens(row["transcript"])
        hyp_chars = character_tokens(hypothesis)
        char_errors = levenshtein(ref_chars, hyp_chars)
        total_ref_words += len(reference)
        total_word_errors += word_errors
        total_ref_chars += len(ref_chars)
        total_char_errors += char_errors
        results.append({
            **row,
            "hypothesis": hypothesis,
            "wer": round(word_errors / len(reference), 6) if reference else "",
            "cer": round(char_errors / len(ref_chars), 6) if ref_chars else "",
            "error": "",
        })

    scored = [row for row in results if row.get("wer") not in ("", None)]
    if not scored:
        raise SystemExit("No audio files could be transcribed; no metric was produced.")

    args.out.mkdir(parents=True, exist_ok=True)
    write_csv(args.out / "asr_results.csv", results)
    write_json(args.out / "asr_metrics.json", {
        "status": "run",
        "split": args.split,
        "engine": args.engine,
        "n_files": len(rows),
        "n_scored": len(scored),
        "wer_micro": round(total_word_errors / total_ref_words, 6) if total_ref_words else None,
        "cer_micro": round(total_char_errors / total_ref_chars, 6) if total_ref_chars else None,
        "vad": "not evaluated: the application exposes no segment-level VAD output",
        "three_class_audio": "not applicable: no silence/noise/speech classifier exists",
    })
    write_status("audio_status.json", {
        "status": "run",
        "n_scored": len(scored),
        "wer_micro": round(total_word_errors / total_ref_words, 6) if total_ref_words else None,
    })
    print(f"audio: n={len(scored)} WER={total_word_errors / total_ref_words:.4f}" if total_ref_words else "audio: no words")


if __name__ == "__main__":
    main()
