"""librosa onset/energy fallback for non-speech content (PRD 4.1/4.2).

Only invoked when Whisper returns a sparse/empty transcript — flags audible
changes (tempo shift, dynamic swell, solo entrance) as anchor points for
additional frame extraction."""

from pathlib import Path

import librosa
import numpy as np


def detect_audio_events(audio_path: Path, max_events: int = 15) -> list[float]:
    y, sr = librosa.load(str(audio_path), sr=22050, mono=True)

    onset_env = librosa.onset.onset_strength(y=y, sr=sr)
    onset_frames = librosa.onset.onset_detect(
        onset_envelope=onset_env, sr=sr, backtrack=False, delta=0.4, wait=40
    )
    onset_times = librosa.frames_to_time(onset_frames, sr=sr)

    # RMS energy swells: mark large jumps between 1-second windows.
    hop = 512
    rms = librosa.feature.rms(y=y, hop_length=hop)[0]
    frames_per_sec = sr // hop
    seconds = len(rms) // frames_per_sec
    energy_times = []
    prev = None
    for s in range(seconds):
        window = rms[s * frames_per_sec : (s + 1) * frames_per_sec]
        mean = float(np.mean(window))
        if prev is not None and prev > 0 and (mean / prev > 1.8 or mean / prev < 0.4):
            energy_times.append(float(s))
        prev = mean

    events = sorted(set(round(float(t), 1) for t in list(onset_times) + energy_times))

    # De-duplicate within 5s and thin to the cap.
    deduped: list[float] = []
    for t in events:
        if not deduped or t - deduped[-1] >= 5.0:
            deduped.append(t)
    if len(deduped) > max_events:
        step = len(deduped) // max_events + 1
        deduped = deduped[::step][:max_events]
    return deduped
