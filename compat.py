"""
Compatibility shim for torchaudio v2.11+

torchaudio v2.11 removed torchaudio.backend.common.AudioMetaData,
torchaudio.info(), torchaudio.load(), and torchaudio.save().
DeepFilterNet (v0.5.6) depends on these APIs.

This module patches them back using soundfile as the backend.
Import this module BEFORE importing anything from `df`.
"""

import sys
import types
from collections import namedtuple

import torch
import torchaudio

# Only apply patches if the APIs are missing (torchaudio >= 2.11)
_NEEDS_PATCH = not hasattr(torchaudio, "info")

if _NEEDS_PATCH:
    import numpy as np
    import soundfile as sf

    # 1. Recreate AudioMetaData
    AudioMetaData = namedtuple(
        "AudioMetaData",
        ["sample_rate", "num_frames", "num_channels", "bits_per_sample", "encoding"],
    )

    # 2. Shim torchaudio.backend.common module
    backend = types.ModuleType("torchaudio.backend")
    common = types.ModuleType("torchaudio.backend.common")
    common.AudioMetaData = AudioMetaData
    backend.common = common
    sys.modules["torchaudio.backend"] = backend
    sys.modules["torchaudio.backend.common"] = common

    # 3. Shim torchaudio.info
    def _ta_info(filepath, **kwargs):
        info = sf.info(filepath)
        return AudioMetaData(
            sample_rate=info.samplerate,
            num_frames=info.frames,
            num_channels=info.channels,
            bits_per_sample=16,
            encoding="PCM_S",
        )

    torchaudio.info = _ta_info

    # 4. Shim torchaudio.load
    def _ta_load(filepath, **kwargs):
        data, sr = sf.read(filepath, dtype="float32")
        t = torch.from_numpy(data)
        if t.ndim == 1:
            t = t.unsqueeze(0)
        else:
            t = t.T
        return t, sr

    torchaudio.load = _ta_load

    # 5. Shim torchaudio.save
    def _ta_save(filepath, audio, sample_rate):
        if isinstance(audio, torch.Tensor):
            audio = audio.numpy()
        if audio.ndim == 2:
            audio = audio.T
        sf.write(filepath, audio, sample_rate)

    torchaudio.save = _ta_save
