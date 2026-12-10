"""Wake-word gate — "Hey Jarvis" activates listening; only then do we buffer audio.

The privacy-respecting property: NOTHING is buffered before a wake event (no always-on recording).
After wake, audio frames accumulate until trailing silence exceeds `wake_silence_ms`, which closes
the utterance for transcription. This module is a pure state machine — the OpenWakeWord detector and
the audio frames are fed in by the caller, so it's fully unit-testable without audio hardware.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from jarvis.config import get_settings


@dataclass
class WakeGate:
    """Tracks whether we're actively buffering an utterance after a wake word."""

    silence_ms: int = 0
    max_ms: int = 30_000  # hard cap (~960 KB at 16 kHz PCM16) so noisy rooms can't OOM
    active: bool = False
    _buffer: list[bytes] = field(default_factory=list)
    _trailing_silence_ms: int = 0
    _buffered_ms: int = 0
    _saw_speech: bool = False

    def __post_init__(self) -> None:
        if not self.silence_ms:
            self.silence_ms = get_settings().wake_silence_ms

    def wake(self) -> None:
        """A wake word was detected — start buffering this utterance."""
        self.active = True
        self._buffer = []
        self._trailing_silence_ms = 0
        self._buffered_ms = 0
        self._saw_speech = False

    def feed(self, frame: bytes, *, is_speech: bool, frame_ms: int) -> bool:
        """Feed one audio frame. Returns True when the utterance is complete (silence elapsed or
        max duration hit). Drops pure silence with no speech instead of emitting noise."""
        if not self.active:
            return False  # pre-wake: nothing is buffered (the privacy guarantee)
        self._buffer.append(frame)
        self._buffered_ms += frame_ms
        if is_speech:
            self._saw_speech = True
            self._trailing_silence_ms = 0
        else:
            self._trailing_silence_ms += frame_ms
        if self._buffered_ms >= self.max_ms:
            self.active = False
            if not self._saw_speech:
                self._buffer = []
                return False
            return True
        if self._trailing_silence_ms >= self.silence_ms and any(self._buffer):
            self.active = False
            if not self._saw_speech:
                # Pure silence after wake — drop instead of feeding noise to Whisper.
                self._buffer = []
                return False
            return True
        return False

    def take(self) -> bytes:
        """Return the buffered utterance and reset."""
        audio = b"".join(self._buffer)
        self._buffer = []
        self._trailing_silence_ms = 0
        self._buffered_ms = 0
        self._saw_speech = False
        return audio
