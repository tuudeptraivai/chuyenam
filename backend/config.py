"""Cấu hình và đường dẫn dùng chung."""

from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parent.parent
STORAGE = ROOT / "storage"
VOICES_DIR = STORAGE / "voices"
VOICES_INDEX = STORAGE / "voices.json"

# Nơi để trọng số đã rút gọn cho suy luận. Nằm ngoài git (xem .gitignore).
MODELS_DIR = ROOT / "models"

# Tần số lấy mẫu của F5-TTS. Mẫu giọng được chuẩn hoá về mức này ngay khi
# đăng ký, để lúc suy luận không phải resample lại.
SAMPLE_RATE = 24_000

# Mẫu giọng quá ngắn thì clone không ra, quá dài thì tốn RAM mà không tốt thêm.
MIN_REF_SECONDS = 3.0
MAX_REF_SECONDS = 30.0

# Giới hạn độ dài văn bản mỗi lần gọi. 100.000 ký tự ~ 2 tiếng audio.
MAX_TEXT_CHARS = 100_000

# Văn bản dài được tách thành đoạn cỡ này rồi tổng hợp lần lượt, ghi thẳng ra
# đĩa. Nhờ vậy RAM chỉ giữ một đoạn tại một thời điểm, bất kể bài dài bao
# nhiêu — bắt buộc với máy 8GB. Đoạn ngắn cũng cho ngữ điệu tự nhiên hơn.
CHUNK_CHARS = 400

# Quãng nghỉ chèn giữa hai đoạn, cho khỏi dính chữ khi ghép.
GAP_SECONDS = 0.15

# Số bước giải ODE của F5-TTS. Đây là núm chỉnh tốc độ mạnh nhất — thời gian
# tỉ lệ gần như tuyến tính với nó. Đo trên M1 8GB (giọng mẫu 24kHz):
#
#   nfe=32 (mặc định của f5-tts)  17.9x thời gian thực
#   nfe=16                         8.2x
#   nfe=8                          4.2x
#   nfe=4                          2.1x   <- đang dùng
#
# Ít bước hơn = bộ giải thô hơn = giọng có thể méo. Mức 4 do người dùng chọn
# sau khi nghe so sánh cả bốn mức. Muốn đổi thì nghe lại rồi hãy đổi.
NFE_STEP = 4


def pick_device() -> str:
    """Chọn thiết bị tính toán. MPS là GPU của chip M-series."""
    if torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def ensure_dirs() -> None:
    VOICES_DIR.mkdir(parents=True, exist_ok=True)
