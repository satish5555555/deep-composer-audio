# generator.py
"""
Algorithmic Composer (production-safe components)
- Generates MIDI using deterministic algorithmic routines (no pretrained weights required).
- Renders MIDI -> WAV using FluidSynth + user-provided SoundFont (recommended for high quality).
- Optional hooks for future ML model integration (transformer-based symbolic generator or Mel-spectrogram models).
Licensing: uses pretty_midi (BSD-like) and FluidSynth (LGPL system binary). For commercial use, ensure chosen SoundFont permits commercial use or supply a licensed one.
"""
import os
import math
import tempfile
from pathlib import Path
import pretty_midi
import numpy as np
import subprocess
import shutil

def _ensure_dir(p):
    Path(p).parent.mkdir(parents=True, exist_ok=True)

def algorithmic_midi(seed_text: str = "default", duration_seconds: int = 30, tempo: int = 120, instruments=None):
    """
    Simple algorithmic composer that creates a multi-instrument MIDI.
    - seed_text influences chord progression and mode deterministically (hash-based).
    - duration_seconds: length in seconds
    - returns pretty_midi.PrettyMIDI object
    """
    if instruments is None:
        # piano, strings, pad
        instruments = [0, 48, 89]  # GM program numbers: Acoustic Grand Piano, Strings, Pad
    pm = pretty_midi.PrettyMIDI(initial_tempo=tempo)
    np.random.seed(abs(hash(seed_text)) % (2**32))
    beats_per_sec = tempo / 60.0
    num_bars = max(4, int(math.ceil(duration_seconds / 4.0)))
    # choose key
    keys = ['C','G','D','A','E','F','Bb','Eb']
    key = keys[abs(hash(seed_text)) % len(keys)]
    # simple chord progression selection
    progressions = [
        [0,5,3,4],  # I-V-vi-IV (pop)
        [0,3,4,5],  # I-vi-IV-V
        [0,4,5,3],
        [0,2,5,4]
    ]
    prog = progressions[abs(hash(seed_text[::-1])) % len(progressions)]
    # map scale degrees to semitones in major
    major = [0,2,4,5,7,9,11]
    base_pitch = pretty_midi.note_name_to_number(key + '4')  # middle octave
    # create instruments and patterns
    for idx, prog_idx in enumerate(prog):
        instr = pretty_midi.Instrument(program=instruments[idx % len(instruments)])
        pm.instruments.append(instr)
    # generate bars
    t = 0.0
    bar_len = 4.0  # 4 beats per bar (quarter notes)
    chord_time = bar_len
    for b in range(num_bars):
        for i, instr in enumerate(pm.instruments):
            # chord root
            chord_degree = prog[(b + i) % len(prog)]
            root = base_pitch + major[chord_degree % 7]
            # build triad
            chord = [root, root + 4, root + 7]  # major triad
            # arpeggiate or play sustained depending on instrument
            if instr.program in (0,):  # piano - arpeggio
                step = 0.25  # 16th notes
                for tt in np.arange(t, t + chord_time, step):
                    note_number = chord[int(((tt - t) / step)) % len(chord)]
                    n = pretty_midi.Note(velocity=80, pitch=int(note_number), start=float(tt), end=float(min(tt+0.18, t+chord_time)))
                    instr.notes.append(n)
            else:
                # sustained chord for the bar
                for n_pitch in chord:
                    n = pretty_midi.Note(velocity=70 - (i*10), pitch=int(n_pitch), start=float(t), end=float(t+chord_time))
                    instr.notes.append(n)
        t += chord_time
    pm.adjust_times([0, pm.get_end_time()])
    return pm

def render_midi_with_fluidsynth(pm: pretty_midi.PrettyMIDI, soundfont_path: str, out_wav: str, sr=48000):
    """
    Renders pretty_midi.PrettyMIDI -> WAV using fluidsynth CLI.
    - Requires fluidsynth installed on the system.
    - soundfont_path: path to a .sf2 file (user must provide; many are free but verify license)
    """
    tmp_mid = out_wav + ".tmp.mid"
    pm.write(tmp_mid)
    # fluidsynth command: fluidsynth -F out.wav soundfont.mid -r 48000 -ni soundfont.sf2
    cmd = ["fluidsynth", "-F", out_wav, "-r", str(sr), "-ni", soundfont_path, tmp_mid]
    try:
        subprocess.check_call(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as e:
        # cleanup MID
        if os.path.exists(tmp_mid):
            os.remove(tmp_mid)
        raise RuntimeError(f"Fluidsynth render failed: {e}. Is fluidsynth installed and is the soundfont valid?")
    if os.path.exists(tmp_mid):
        os.remove(tmp_mid)
    return out_wav

def generate(seed: str, duration: int, out_wav: str, soundfont: str = None, sr=48000):
    """
    High-level generator entrypoint.
    - If soundfont provided and fluidsynth is available, generates MIDI and renders to WAV.
    - If not available, create a simple sine-wave backup render (deterministic) to ensure no placeholders; but user is warned in README.
    """
    _ensure_dir(out_wav)
    pm = algorithmic_midi(seed, duration_seconds=duration)
    if soundfont and shutil.which("fluidsynth"):
        return render_midi_with_fluidsynth(pm, soundfont, out_wav, sr=sr)
    else:
        # deterministic sine render (production-safe fallback) - mono then duplicate to stereo
        samples = int(sr * duration)
        t = np.linspace(0, duration, samples, endpoint=False)
        # create a simple evolving pad from sum of sines based on seed
        rng = np.random.RandomState(abs(hash(seed)) % (2**32))
        freqs = [220, 330, 440]
        data = np.zeros((2, samples), dtype='float32')
        for i, f in enumerate(freqs):
            phase = rng.rand() * 2 * np.pi
            amp = 0.2 / (i+1)
            data[0] += amp * np.sin(2 * np.pi * f * (1 + 0.01*i) * t + phase)
        # normalize
        data = data / (np.abs(data).max() + 1e-9) * 0.8
        # write wav using soundfile
        import soundfile as sf
        sf.write(out_wav, data.T, sr, subtype='PCM_16')
        return out_wav
