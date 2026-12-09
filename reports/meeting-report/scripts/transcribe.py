#!/usr/bin/env python3
"""Transcribe meeting audio with faster-whisper; timestamps + progress.

Dependencies: faster-whisper (pulls ctranslate2, tokenizers, huggingface_hub, av,
numpy). The model is downloaded from Hugging Face on first run (network); later
runs work offline. See references/asr-notes.md for parameters and rationale.

Usage:
    python transcribe.py --wav meeting-16k.wav --out-json transcript.json \
        --out-txt transcript.txt [--model large-v3] [--device auto] [--language ru]
"""
import argparse
import json
import os
import sys
import time


def fmt_ts(seconds: float) -> str:
    s = int(seconds)
    if s >= 3600:
        return f"{s // 3600}:{(s % 3600) // 60:02d}:{s % 60:02d}"
    return f"{s // 60:02d}:{s % 60:02d}"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--wav", required=True, help="16 kHz mono WAV from extract_audio.py")
    ap.add_argument("--out-json", required=True)
    ap.add_argument("--out-txt", required=True)
    ap.add_argument("--model", default="large-v3", help="model name or size (default large-v3)")
    ap.add_argument("--model-dir", default=None, help="local model directory (offline)")
    ap.add_argument("--device", default="auto", choices=["auto", "cuda", "cpu"])
    ap.add_argument("--language", default="ru", help="language code or 'auto' (default ru)")
    ap.add_argument("--beam", type=int, default=5)
    ap.add_argument("--cpu-threads", type=int, default=8)
    ap.add_argument("--prompt", default="Встреча по проекту, техническая дискуссия, деловые договорённости.")
    args = ap.parse_args()

    os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("ERROR: install dependencies first: pip install faster-whisper")

    model_id = args.model_dir or args.model
    devices = [args.device] if args.device != "auto" else ["cuda", "cpu"]
    model = None
    used_device = None
    for dev in devices:
        compute = "float16" if dev == "cuda" else "int8"
        try:
            print(f"loading model {model_id} on {dev}/{compute} ...", flush=True)
            model = WhisperModel(model_id, device=dev, compute_type=compute,
                                 cpu_threads=args.cpu_threads)
            used_device = dev
            break
        except Exception as exc:  # CUDA OOM / no CUDA / missing libs -> fallback
            print(f"NOTE: {dev} failed ({exc}); trying next device", flush=True)
    if model is None:
        sys.exit("ERROR: could not load the model on any device")

    print("transcribing ...", flush=True)
    t0 = time.time()
    segments, info = model.transcribe(
        args.wav,
        language=None if args.language == "auto" else args.language,
        task="transcribe",
        beam_size=args.beam,
        vad_filter=True,
        vad_parameters=dict(min_silence_duration_ms=500, speech_pad_ms=200),
        condition_on_previous_text=False,
        word_timestamps=False,
        initial_prompt=args.prompt,
    )
    print("detected language:", info.language, "prob", round(info.language_probability, 3), flush=True)

    rows = []
    last = 0.0
    with open(args.out_txt, "w", encoding="utf-8") as txt:
        for s in segments:
            rec = {"start": round(s.start, 2), "end": round(s.end, 2),
                   "text": s.text.strip(),
                   "no_speech": round(getattr(s, "no_speech_prob", 0.0), 3)}
            rows.append(rec)
            txt.write(f"[{fmt_ts(s.start)}] {rec['text']}\n")
            txt.flush()
            if s.start - last > 120:
                print(f"  ... {fmt_ts(s.start)} elapsed {time.time() - t0:.0f}s", flush=True)
                last = s.start

    payload = {"source": os.path.abspath(args.wav), "language": info.language,
               "duration": round(info.duration, 2), "model": args.model,
               "device": used_device, "engine": "faster-whisper", "segments": rows}
    with open(args.out_json, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
    print(f"DONE {len(rows)} segments in {time.time() - t0:.0f}s -> {args.out_txt}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
