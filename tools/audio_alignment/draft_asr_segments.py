#!/usr/bin/env python3
"""Draft speech segments for manual Al-Kahf verse alignment.

This is NOT verse alignment: ASR chunks are draft anchors. Manually review
Arabic/Chichewa text and verse boundaries before populating Werenga timing JSON.
Run on the uploaded MP3 locally; the audio is not sent to a server.
"""
import argparse
import json
from pathlib import Path

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("audio", type=Path)
    parser.add_argument("--model", default="small", choices=["tiny", "base", "small"])
    parser.add_argument("--output", type=Path, default=Path("kahf_asr_draft.json"))
    args = parser.parse_args()
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        raise SystemExit("Install first: pip install faster-whisper")

    # CPU int8 is selected for modest RAM/CPU hardware.
    model = WhisperModel(args.model, device="cpu", compute_type="int8")
    segments, info = model.transcribe(
        str(args.audio), language=None, task="transcribe",
        beam_size=3, vad_filter=True, word_timestamps=True
    )
    rows = []
    for segment in segments:
        rows.append({
            "start": round(segment.start, 3),
            "end": round(segment.end, 3),
            "text": segment.text.strip(),
            "words": [
                {"start": round(w.start, 3), "end": round(w.end, 3),
                 "text": w.word, "confidence": getattr(w, "probability", None)}
                for w in (segment.words or [])
            ]
        })
    payload = {
        "audio_file": str(args.audio),
        "duration_seconds": info.duration,
        "detected_language": info.language,
        "language_probability": info.language_probability,
        "warning": "ASR timestamps are draft speech segments, NOT verified Ayah boundaries. Review text and align manually.",
        "segments": rows
    }
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {len(rows)} draft segments to {args.output}")

if __name__ == "__main__":
    main()
