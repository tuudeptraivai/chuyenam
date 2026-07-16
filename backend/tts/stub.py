"""Engine giả lập — dùng để dựng và kiểm thử đường ống trước khi có model thật.

KHÔNG đọc được chữ. Nó phát ra chuỗi âm thanh nghe như tiếng nói lầm rầm, độ
dài tỉ lệ với độ dài văn bản. Mục đích là kiểm tra toàn bộ luồng
frontend -> API -> WAV -> phát lại chạy đúng, mà không cần tải model 1000h.

Sẽ được thay bằng f5.py ở Giai đoạn 4.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from ..config import SAMPLE_RATE

# Tốc độ đọc giả định, dùng để suy ra độ dài audio từ độ dài văn bản.
CHARS_PER_SECOND = 14.0


class StubEngine:
    name = "stub"
    needs_reference = False  # tự tạo âm thanh, không cần mẫu

    def load(self) -> None:
        pass

    def synthesize(
        self,
        text: str,
        ref_audio: Path | None = None,
        ref_text: str = "",
    ) -> np.ndarray:
        duration = max(0.4, len(text) / CHARS_PER_SECOND)
        t = np.linspace(0.0, duration, int(SAMPLE_RATE * duration), endpoint=False)

        # Cao độ nền đổi theo mẫu giọng, để nghe ra được là hai giọng khác nhau
        # khi thử chọn giọng trên giao diện.
        base_hz = 110.0 if ref_audio is None else 90.0 + (hash(ref_audio.name) % 80)

        # Ngân nga quanh cao độ nền + hoà âm bậc hai, cho ra âm nghe giống
        # giọng người hơn là tiếng bíp thuần.
        vibrato = 1.0 + 0.06 * np.sin(2 * np.pi * 4.5 * t)
        wave = 0.5 * np.sin(2 * np.pi * base_hz * vibrato * t)
        wave += 0.25 * np.sin(2 * np.pi * 2 * base_hz * vibrato * t)

        # Ngắt nhịp theo âm tiết để có cảm giác lời nói, không phải một tiếng ù dài.
        syllable = 0.5 + 0.5 * np.sin(2 * np.pi * 3.2 * t)
        wave *= syllable

        # Vuốt biên độ hai đầu cho khỏi "bụp" khi bắt đầu và kết thúc.
        fade = int(0.01 * SAMPLE_RATE)
        wave[:fade] *= np.linspace(0, 1, fade)
        wave[-fade:] *= np.linspace(1, 0, fade)

        return (wave * 0.3).astype(np.float32)
