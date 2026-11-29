"""Build assets/voice/speech_pack.npz: every sentence the robot says, with Piper, at 16 kHz (P1 S14).

Needs the Piper voice (assets/voice/README.md) and `uv sync --extra voice`. Usage:
    uv run python scripts/build_speech_pack.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from jigsaw.voice.pack import PACK, build_pack  # noqa: E402


def main() -> int:
    n = build_pack()
    try:
        shown = PACK.relative_to(Path.cwd()).as_posix()
    except ValueError:
        shown = str(PACK)
    print(f"{n} sentences, {PACK.stat().st_size / 1e6:.1f} MB -> {shown}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
