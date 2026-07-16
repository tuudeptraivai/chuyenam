"""Cấu hình và đường dẫn dùng chung."""

from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parent.parent
STORAGE = ROOT / "storage"
VOICES_DIR = STORAGE / "voices"
VOICES_INDEX = STORAGE / "voices.json"

# Tần số lấy mẫu của F5-TTS. Mẫu giọng được chuẩn hoá về mức này ngay khi
# đăng ký, để lúc suy luận không phải resample lại.
SAMPLE_RATE = 24_000

# Mẫu giọng quá ngắn thì clone không ra, quá dài thì tốn RAM mà không tốt thêm.
MIN_REF_SECONDS = 3.0
MAX_REF_SECONDS = 30.0

# Giới hạn độ dài văn bản mỗi lần gọi. Với 8GB RAM, văn bản dài phải tách câu
# rồi ghép (Giai đoạn 5) chứ không đưa cả bài vào một lần.
MAX_TEXT_CHARS = 2_000


def pick_device() -> str:
    """Chọn thiết bị tính toán. MPS là GPU của chip M-series."""
    if torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def ensure_dirs() -> None:
    VOICES_DIR.mkdir(parents=True, exist_ok=True)
