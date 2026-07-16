"""Giao diện chung cho mọi engine TTS.

Toàn bộ phần còn lại của app chỉ biết tới `TTSEngine`, không biết engine nào
đang chạy bên dưới. Nhờ vậy việc đổi model — ví dụ khi cần chuyển từ F5-TTS
(cấm thương mại) sang Piper + OpenVoice (MIT) — chỉ đụng vào một file trong
thư mục này, xem README phần Giấy phép.
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

import numpy as np


class TTSEngine(Protocol):
    """Engine tổng hợp giọng nói.

    Engine phải tự nạp model trong `load()`, và `load()` chỉ được gọi một lần
    lúc khởi động server — nạp lại mỗi request sẽ làm cạn RAM.
    """

    name: str

    # Engine có bắt buộc phải có giọng mẫu mới đọc được không.
    #
    # F5-TTS là model zero-shot cloning: nó KHÔNG có giọng riêng nào, luôn cần
    # một mẫu để bắt chước. Ngược lại engine giả lập (hay Piper) có sẵn giọng
    # và đọc được ngay. Frontend đọc cờ này qua /api/health để biết có nên bày
    # ô "Giọng mặc định" hay không.
    needs_reference: bool

    def load(self) -> None:
        """Nạp model vào bộ nhớ. Gọi một lần duy nhất."""
        ...

    def synthesize(
        self,
        text: str,
        ref_audio: Path | None = None,
        ref_text: str = "",
    ) -> np.ndarray:
        """Đọc `text` thành sóng âm mono float32 ở SAMPLE_RATE.

        `ref_audio` là mẫu giọng cần clone; None nghĩa là dùng giọng mặc định.
        `ref_text` là nội dung người ta nói trong mẫu — F5-TTS cần biết để
        clone chính xác, engine nào không cần thì bỏ qua.
        """
        ...
