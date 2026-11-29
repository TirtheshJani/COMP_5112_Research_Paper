"""Prebuilt speech (P1 S13, S14): every sentence synthesized once, so the demo needs neither Piper nor its voice.

The pack is an np.savez_compressed file: `texts` (array of str) and `clip_<i>` (int16 mono at PACK_RATE) for
texts[i]. synthesizer() looks a sentence up in the pack, then asks tts.synthesize, and when Piper or its voice
is missing returns silence as long as the sentence would take, with one warning: the sentence is on screen anyway.
"""
import logging
from collections.abc import Callable
from pathlib import Path

import numpy as np

from jigsaw.robot.reachy import resample
from jigsaw.voice import tts

log = logging.getLogger(__name__)

PACK = tts.VOICE_DIR / "speech_pack.npz"      # git-ignored, like the voice file
PACK_RATE = 16000
SILENT_S_PER_CHAR = 0.06


def build_pack(path: Path = PACK, synthesize: Callable[[str], tuple[np.ndarray, int]] = tts.synthesize) -> int:
    """Synthesize every sentence of tts.all_sentences() at PACK_RATE, 16-bit, into path. Returns the count."""
    texts = tts.all_sentences()
    arrays: dict[str, np.ndarray] = {"texts": np.array(texts)}
    for i, text in enumerate(texts):
        pcm, rate = synthesize(text)
        pcm = np.clip(resample(np.asarray(pcm, np.float32), rate, PACK_RATE), -1.0, 1.0)
        arrays[f"clip_{i}"] = np.round(pcm * 32767).astype(np.int16)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, **arrays)
    log.info("speech pack: %d sentences -> %s", len(texts), path)
    return len(texts)


def load_pack(path: Path = PACK) -> dict[str, np.ndarray] | None:
    """Sentence -> int16 clip at PACK_RATE, or None when there is no pack."""
    path = Path(path)
    if not path.is_file():
        return None
    with np.load(path, allow_pickle=False) as z:
        return {str(t): z[f"clip_{i}"] for i, t in enumerate(z["texts"])}


def synthesizer(path: Path = PACK) -> Callable[[str], tuple[np.ndarray, int]]:
    """A synthesize function: the pack first, then tts.synthesize, then silence (FileNotFoundError, ImportError)."""
    clips = load_pack(path) or {}
    log.info("speech pack %s: %d sentences", path, len(clips))
    silent = False

    def say(text: str) -> tuple[np.ndarray, int]:
        nonlocal silent
        if text in clips:
            return clips[text].astype(np.float32) / 32767, PACK_RATE
        if not silent:
            try:
                return tts.synthesize(text)
            except (FileNotFoundError, ImportError) as e:
                log.warning("speech is silent: no speech pack at %s and no Piper voice (%s)", path, e)
                silent = True
        return np.zeros(round(len(text) * SILENT_S_PER_CHAR * PACK_RATE), np.float32), PACK_RATE

    return say
