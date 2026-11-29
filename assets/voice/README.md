# Piper voice files

Not committed (see `.gitignore` here). Put these two files in this folder:

- `en_US-lessac-medium.onnx`
- `en_US-lessac-medium.onnx.json`

Source: the Piper voices on Hugging Face (`rhasspy/piper-voices`, `en/en_US/lessac/medium`). The same files already exist
in the `rocky_mini` repo root and can be copied. Sample rate is 22,050 Hz. To use another location set `JIGSAW_PIPER_VOICE`.

Install the engine with `uv sync --extra voice`. Without the voice file the Piper tests skip.

## Speech pack

`assets/voice/speech_pack.npz` holds every sentence the robot says (143: 35 positions x 4 turns, plus 3 reject
sentences), synthesized once at 16 kHz, 16-bit. With it the demo speaks without Piper; without it the demo falls
back to Piper, and without Piper it stays silent and the sentence is still on screen. It is git-ignored like the
voice. Build it once, after the voice files above are in place and `uv sync --extra voice` has run:
`uv run python scripts/build_speech_pack.py` (prints `143 sentences, <MB> MB -> assets/voice/speech_pack.npz`).
Rebuild it whenever a sentence in `jigsaw/voice/phrases.py` changes.
