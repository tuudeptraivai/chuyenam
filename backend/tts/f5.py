"""Engine F5-TTS bản fine-tune tiếng Việt (1000 giờ dữ liệu ViVoice).

GIẤY PHÉP: model này là CC-BY-NC-SA-4.0 — CẤM DÙNG THƯƠNG MẠI. Ràng buộc
thừa hưởng từ bộ dữ liệu Emilia (BY-NC 4.0) mà F5-TTS được pretrain trên đó,
nên mã nguồn MIT của F5-TTS không gỡ được ràng buộc này. Xem README.

Model tải một lần rồi nằm trong cache HuggingFace (~/.cache/huggingface),
không nằm trong repo.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import torch
from f5_tts.infer.utils_infer import (
    infer_process,
    load_model,
    load_vocoder,
    preprocess_ref_audio_text,
)
from f5_tts.model import DiT
from huggingface_hub import hf_hub_download
from safetensors.torch import save_file

from ..config import MODELS_DIR, NFE_STEP, pick_device

REPO = "hynt/F5-TTS-Vietnamese-ViVoice"

# Trong repo này, vocab.txt bị đặt tên là config.json — model card nói rõ.
# Đừng "sửa" thành vocab.txt: file đó không tồn tại.
VOCAB_FILE = "config.json"
CKPT_FILE = "model_last.pt"

# Kiến trúc F5TTS_Base, chép từ f5_tts/configs/F5TTS_Base.yaml. Phải khớp
# chính xác với lúc train, sai một tham số là trọng số nạp vào không đúng chỗ.
ARCH = dict(
    dim=1024,
    depth=22,
    heads=16,
    ff_mult=2,
    text_dim=512,
    text_mask_padding=False,
    conv_layers=4,
    pe_attn_head=1,
)

VOCODER = "vocos"

# Trọng số đã rút gọn, chỉ dùng cho suy luận.
SLIM_CKPT = MODELS_DIR / "f5_vi_ema.safetensors"


def _slim_checkpoint() -> Path:
    """Rút checkpoint huấn luyện 5.39GB xuống còn ~1.35GB trọng số suy luận.

    File gốc trên HuggingFace là checkpoint TRAIN: nó chứa trọng số EMA (thứ
    duy nhất cần để suy luận), trọng số thường, và trạng thái optimizer. Ba
    phần sau cộng lại khoảng 4GB hoàn toàn vô dụng khi chỉ đọc văn bản.

    Tệ hơn: load_checkpoint của f5-tts gọi torch.load KHÔNG mmap, tức nhồi cả
    5.39GB vào bộ nhớ. Trên máy 8GB đây chính là ranh giới giữa chạy được và
    chết vì hết RAM.

    Nên ta trích riêng phần EMA một lần rồi ghi ra .safetensors. Bản thân bước
    trích cũng dùng mmap=True nên đọc lười theo trang, không cần 5.39GB RAM.
    Chạy một lần duy nhất; các lần sau dùng lại file đã có.
    """
    if SLIM_CKPT.exists():
        return SLIM_CKPT

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    fat = hf_hub_download(REPO, CKPT_FILE)

    print("[chuyenam] rút gọn checkpoint (chỉ làm một lần)…")
    ckpt = torch.load(fat, map_location="cpu", mmap=True, weights_only=True)

    # Bỏ tiền tố "ema_model." và hai khoá kế toán của EMA. load_checkpoint sẽ
    # làm đúng bước này nữa, nhưng khi đó là no-op — vô hại.
    ema = {
        k.replace("ema_model.", ""): v.contiguous()  # safetensors đòi liền mạch
        for k, v in ckpt["ema_model_state_dict"].items()
        if k not in ("initted", "step") and torch.is_tensor(v)
    }
    save_file(ema, str(SLIM_CKPT))
    del ckpt, ema

    print(f"[chuyenam] đã ghi {SLIM_CKPT.name} ({SLIM_CKPT.stat().st_size / 1e9:.2f} GB)")
    return SLIM_CKPT


class F5Engine:
    name = "f5-tts-vietnamese"
    needs_reference = True  # zero-shot cloning: không có giọng mẫu thì chịu

    def __init__(self) -> None:
        self.model = None
        self.vocoder = None
        self.device = "cpu"
        # Mẫu giọng đã xử lý, khoá theo đường dẫn file.
        #
        # preprocess_ref_audio_text đọc file từ đĩa, cắt lặng và xén xuống 12s.
        # Kết quả chỉ phụ thuộc mẫu, không phụ thuộc văn bản cần đọc — mà văn
        # bản dài bị tách thành hàng trăm đoạn, mỗi đoạn một lần gọi
        # synthesize. Không nhớ lại thì cùng một mẫu bị xử lý lại hàng trăm
        # lần cho ra đúng một kết quả.
        self._ref_cache: dict[str, tuple[str, str]] = {}

    def load(self) -> None:
        self.device = pick_device()

        vocab_path = hf_hub_download(REPO, VOCAB_FILE)
        ckpt_path = _slim_checkpoint()

        self.vocoder = load_vocoder(vocoder_name=VOCODER, device=self.device)
        self.model = load_model(
            DiT,
            ARCH,
            str(ckpt_path),
            mel_spec_type=VOCODER,
            vocab_file=vocab_path,
            device=self.device,
        )

    def synthesize(
        self,
        text: str,
        ref_audio: Path | None = None,
        ref_text: str = "",
    ) -> np.ndarray:
        if ref_audio is None:
            raise ValueError(
                "F5-TTS cần một giọng mẫu để bắt chước — hãy chọn hoặc thêm một giọng."
            )

        # Chuẩn hoá mẫu (cắt lặng, xén 12s) theo cách F5-TTS mong đợi. Kết quả
        # nhớ lại theo mẫu — xem chú thích ở __init__.
        key = str(ref_audio)
        if key not in self._ref_cache:
            self._ref_cache[key] = preprocess_ref_audio_text(key, ref_text)
        ref_audio_p, ref_text_p = self._ref_cache[key]

        # Model card yêu cầu đưa văn bản về chữ thường trước khi suy luận.
        wave, _sr, _spec = infer_process(
            ref_audio_p,
            ref_text_p,
            text.lower(),
            self.model,
            self.vocoder,
            mel_spec_type=VOCODER,
            nfe_step=NFE_STEP,  # núm tốc độ — xem chú thích ở config.py
            device=self.device,
        )
        # infer_process trả về đúng 24kHz — khớp SAMPLE_RATE của app.
        return np.asarray(wave, dtype=np.float32)
