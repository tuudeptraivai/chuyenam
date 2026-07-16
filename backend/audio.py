"""Xử lý mẫu giọng đầu vào.

Chất lượng clone phụ thuộc vào mẫu nhiều hơn phụ thuộc vào model, nên bước
chuẩn hoá này quan trọng không kém phần chạy model.
"""

from __future__ import annotations

import io
import subprocess
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf

from .config import MAX_REF_SECONDS, MIN_REF_SECONDS, SAMPLE_RATE


class AudioError(ValueError):
    """Mẫu giọng không dùng được — thông điệp hiển thị thẳng cho người dùng."""


def prepare_reference(raw: bytes) -> np.ndarray:
    """Chuẩn hoá mẫu giọng: mono, 24kHz, cắt lặng, chuẩn âm lượng.

    Nhận bytes của bất kỳ định dạng nào librosa đọc được (wav, mp3, m4a, webm
    do trình duyệt ghi ra...).
    """
    try:
        wave, _ = librosa.load(io.BytesIO(raw), sr=SAMPLE_RATE, mono=True)
    except Exception as exc:  # librosa ném đủ loại lỗi tuỳ codec
        raise AudioError(f"Không đọc được file âm thanh: {exc}") from exc

    if wave.size == 0:
        raise AudioError("File âm thanh rỗng.")

    # Cắt khoảng lặng đầu/cuối. Khoảng lặng trong mẫu sẽ bị model học theo và
    # tái hiện thành những quãng ngắt lạ trong giọng đầu ra.
    wave, _ = librosa.effects.trim(wave, top_db=30)

    duration = len(wave) / SAMPLE_RATE
    if duration < MIN_REF_SECONDS:
        raise AudioError(
            f"Mẫu giọng chỉ dài {duration:.1f} giây sau khi cắt lặng, "
            f"cần ít nhất {MIN_REF_SECONDS:.0f} giây."
        )

    # Dài quá thì cắt bớt: không giúp clone tốt hơn mà chỉ tốn RAM.
    if duration > MAX_REF_SECONDS:
        wave = wave[: int(MAX_REF_SECONDS * SAMPLE_RATE)]

    # Chuẩn âm lượng về mức nhất quán giữa các mẫu.
    peak = np.abs(wave).max()
    if peak < 1e-4:
        raise AudioError("Mẫu giọng gần như im lặng — kiểm tra lại micro.")
    wave = wave / peak * 0.95

    return wave.astype(np.float32)


def to_wav_bytes(wave: np.ndarray, sample_rate: int = SAMPLE_RATE) -> bytes:
    buf = io.BytesIO()
    sf.write(buf, wave, sample_rate, format="WAV", subtype="PCM_16")
    return buf.getvalue()


def wav_to_mp3(wav_path: Path, mp3_path: Path, bitrate: str = "128k") -> None:
    """Chuyển WAV sang MP3 bằng ffmpeg.

    WAV 24kHz mono khoảng 2.9MB mỗi phút — bài dài ra file rất nặng. MP3 128k
    nhỏ hơn cỡ 6 lần, đủ tốt cho giọng nói.

    Cần ffmpeg trên máy (brew install ffmpeg). Đây cũng chính là thứ torchaudio
    cần để đọc giọng mẫu, nên nếu app chạy được thì ffmpeg đã có.
    """
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav_path),
         "-codec:a", "libmp3lame", "-b:a", bitrate, str(mp3_path)],
        check=True,
        capture_output=True,
    )


def save_wav(wave: np.ndarray, path: Path, sample_rate: int = SAMPLE_RATE) -> None:
    sf.write(path, wave, sample_rate, format="WAV", subtype="PCM_16")


def duration_of(wave: np.ndarray, sample_rate: int = SAMPLE_RATE) -> float:
    return len(wave) / sample_rate
