"""Quản lý thư viện giọng đã đăng ký.

Lưu trên đĩa: mỗi giọng là một file WAV trong storage/voices/ cộng một dòng
trong storage/voices.json. Không dùng database — số lượng giọng của một người
dùng cá nhân không đáng để kéo thêm phụ thuộc.
"""

from __future__ import annotations

import json
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path

from . import audio
from .config import VOICES_DIR, VOICES_INDEX, ensure_dirs


@dataclass
class Voice:
    id: str
    name: str
    # Nội dung người nói trong mẫu. F5-TTS cần biết để clone chính xác.
    ref_text: str
    duration: float

    @property
    def path(self) -> Path:
        return VOICES_DIR / f"{self.id}.wav"


def _load_index() -> dict[str, Voice]:
    if not VOICES_INDEX.exists():
        return {}
    raw = json.loads(VOICES_INDEX.read_text(encoding="utf-8"))
    return {vid: Voice(**data) for vid, data in raw.items()}


def _save_index(voices: dict[str, Voice]) -> None:
    ensure_dirs()
    payload = {vid: asdict(v) for vid, v in voices.items()}
    VOICES_INDEX.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def list_voices() -> list[Voice]:
    return sorted(_load_index().values(), key=lambda v: v.name.lower())


def get(voice_id: str) -> Voice | None:
    return _load_index().get(voice_id)


def register(name: str, ref_text: str, raw_audio: bytes) -> Voice:
    """Đăng ký giọng mới từ mẫu ghi âm.

    Ném AudioError nếu mẫu không đạt (quá ngắn, im lặng, hỏng file).
    """
    wave = audio.prepare_reference(raw_audio)

    ensure_dirs()
    voice = Voice(
        id=uuid.uuid4().hex[:12],
        name=name.strip() or "Giọng chưa đặt tên",
        ref_text=ref_text.strip(),
        duration=round(audio.duration_of(wave), 2),
    )
    audio.save_wav(wave, voice.path)

    voices = _load_index()
    voices[voice.id] = voice
    _save_index(voices)
    return voice


def delete(voice_id: str) -> bool:
    voices = _load_index()
    voice = voices.pop(voice_id, None)
    if voice is None:
        return False
    voice.path.unlink(missing_ok=True)
    _save_index(voices)
    return True
