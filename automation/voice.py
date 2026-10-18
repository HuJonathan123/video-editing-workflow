#!/usr/bin/env python3
"""Offline neural female narration. No cloning or network at synthesis time."""
import argparse
from pathlib import Path
import time
import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--text-file', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--voice', default='af_heart')
    parser.add_argument('--speed', type=float, default=1.02)
    args = parser.parse_args()
    if not .8 <= args.speed <= 1.25:
        raise ValueError('Narration speed must be 0.8–1.25')
    text = args.text_file.read_text(encoding='utf-8').strip()
    if not text:
        raise ValueError('Narration text is empty')
    model = ROOT / 'models/kokoro-v1.0.onnx'
    voices = ROOT / 'models/voices-v1.0.bin'
    if not model.exists() or not voices.exists():
        raise RuntimeError('Local neural voice model is missing; do not fall back to robotic system narration')
    started = time.monotonic()
    kokoro = Kokoro(str(model), str(voices))
    samples, rate = kokoro.create(text, voice=args.voice, speed=args.speed, lang='en-us',
                                  sentence_pause=.20, clause_pause=.08)
    if not np.isfinite(samples).all() or not len(samples) or np.max(np.abs(samples)) < .001:
        raise RuntimeError('Voice generation produced invalid or silent audio')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    sf.write(args.output, samples, rate, subtype='PCM_16')
    print(f'{args.voice}: {len(samples)/rate:.2f}s audio, generated in {time.monotonic()-started:.2f}s')


if __name__ == '__main__':
    main()
