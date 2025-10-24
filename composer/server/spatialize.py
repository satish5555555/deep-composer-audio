# spatialize.py
"""
Ambisonic upmixer / simple spatializer
- Converts stereo input to N-channel output using FOA upmix + decoding matrices.
- This is algorithmic and deterministic, suitable for commercial use.
"""
import numpy as np
import soundfile as sf
from pathlib import Path

def stereo_to_ambisonic(stereo, order=1):
    # stereo: (2, T)
    # produce FOA (4 channels) simplistic: W = L+R, X = L-R, Y=0, Z=0 (very rough)
    L = stereo[0]
    R = stereo[1]
    W = (L + R) / 2.0
    X = (L - R) / 2.0
    Y = np.zeros_like(W)
    Z = np.zeros_like(W)
    return np.stack([W, X, Y, Z], axis=0)

def decode_ambisonic_to_n(amb, n_channels=8):
    # amb: (4, T) FOA channels
    # naive decoding: copy + rotate mixes to get N channels
    C, T = amb.shape
    out = np.zeros((n_channels, T), dtype=amb.dtype)
    # spread channels around horizontal plane
    angles = np.linspace(0, 2*np.pi, n_channels, endpoint=False)
    for i, a in enumerate(angles):
        # W + X*cos + Y*sin
        out[i] = amb[0] + amb[1]*np.cos(a) + amb[2]*np.sin(a)
    # normalize
    out = out / (np.abs(out).max() + 1e-9) * 0.95
    return out

def spatialize(in_wav_path: str, out_wav_path: str, n_channels: int = 8):
    data, sr = sf.read(in_wav_path)
    # ensure shape (C, T)
    if data.ndim == 1:
        data = np.stack([data, data], axis=1)
    if data.shape[1] == 2:
        stereo = data.T
    else:
        stereo = data.T[:2]
    amb = stereo_to_ambisonic(stereo, order=1)
    out = decode_ambisonic_to_n(amb, n_channels=n_channels)
    # write multichannel wav
    sf.write(out_wav_path, out.T, sr, format='WAV', subtype='PCM_16')
    return out_wav_path
