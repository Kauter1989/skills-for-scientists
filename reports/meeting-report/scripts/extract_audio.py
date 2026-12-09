#!/usr/bin/env python3
"""Extract the audio track of a meeting recording to 16 kHz mono PCM WAV.

Dependencies: av, numpy (binary wheels bundle FFmpeg; no external ffmpeg needed).
Part of the meeting-report skill. Deterministic, no network.

Usage:
    python extract_audio.py --src recording.webm --out meeting-16k.wav [--rate 16000]
"""
import argparse
import sys
import wave

try:
    import av
    import numpy as np
except ImportError:
    sys.exit("ERROR: install dependencies first: pip install av numpy")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--src", required=True, help="path to the recording (webm/mp4/m4a/wav/ogg/mp3/...)")
    ap.add_argument("--out", required=True, help="output WAV path")
    ap.add_argument("--rate", type=int, default=16000, help="target sample rate, Hz (default 16000)")
    args = ap.parse_args()

    container = av.open(args.src)
    astreams = [s for s in container.streams if s.type == "audio"]
    if not astreams:
        sys.exit(f"ERROR: no audio stream in {args.src}")
    if len(astreams) > 1:
        print(f"NOTE: {len(astreams)} audio streams found; using the first one", flush=True)
    astream = astreams[0]
    dur = float(container.duration or 0) / 1e6
    print("source:", astream.codec_context.name, astream.codec_context.sample_rate, "Hz",
          astream.codec_context.channels, "ch", "| duration", round(dur, 1), "s", flush=True)

    resampler = av.AudioResampler(format="s16", layout="mono", rate=args.rate)
    frames_written = 0
    with wave.open(args.out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(args.rate)
        for frame in container.decode(astream):
            for rf in resampler.resample(frame):
                arr = rf.to_ndarray()
                if arr.ndim == 2:
                    arr = arr.reshape(-1) if arr.shape[0] == 1 else arr.T.reshape(-1)
                w.writeframes(arr.astype(np.int16, copy=False).tobytes())
                frames_written += arr.size
        for rf in resampler.resample(None):
            arr = rf.to_ndarray()
            if arr.ndim == 2:
                arr = arr.reshape(-1) if arr.shape[0] == 1 else arr.T.reshape(-1)
            w.writeframes(arr.astype(np.int16, copy=False).tobytes())
            frames_written += arr.size

    print(f"wrote {frames_written} samples = {frames_written / args.rate:.1f} s -> {args.out}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
