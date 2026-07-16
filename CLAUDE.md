# CLAUDE.md

Hướng dẫn cho Claude Code khi làm việc trong repo này.

**Đọc `AGENTS.md` trước file này.** `AGENTS.md` là hợp đồng vận hành của dự án
và có thẩm quyền cao hơn; file này chỉ bổ sung phần đặc thù của repo. Khi hai
file mâu thuẫn, theo `AGENTS.md`.

## Dự án

Web app chuyển văn bản tiếng Việt thành giọng nói, có clone giọng thật từ mẫu
ghi âm ngắn. Chạy hoàn toàn trên localhost, không dùng API bên thứ ba, không
tốn phí.

- **Ngôn ngữ đọc**: tiếng Việt
- **Mục đích**: cá nhân / học tập — **không dùng thương mại**
- **Máy**: MacBook Apple M1, 8GB RAM

Ngôn ngữ (theo `AGENTS.md` §13):

- **Trao đổi, hỏi và xác nhận với người dùng: tiếng Việt.**
- **Issue, comment và PR trên GitHub: tiếng Anh.**
- Comment trong code: tiếng Việt (đặc thù repo này, xem code hiện có).

## Môi trường — đọc trước khi chạy bất cứ lệnh Python nào

**Luôn dùng `.venv/bin/python`, không bao giờ dùng `python3` trần.**

`python3` mặc định của hệ thống là **3.14**, và PyTorch chưa hỗ trợ 3.14 — mọi
lệnh chạy bằng nó sẽ hỏng. venv được tạo từ `/opt/homebrew/bin/python3.11`
(đã có sẵn trên máy, arm64 native, đừng cài lại).

```bash
.venv/bin/python check_mps.py          # xác nhận GPU M1 (MPS) chạy được
.venv/bin/uvicorn backend.main:app --reload
```

## Kiến trúc

```text
Trình duyệt (frontend JS)  ──HTTP──>  FastAPI (localhost:8000)
```

Backend là Python vì mọi model clone giọng đều là PyTorch. Frontend sẽ là JS
thuần/Vite, chạy ở cổng 5173 lúc phát triển (đã mở sẵn CORS cho cổng này).

| File | Việc |
|------|------|
| `backend/main.py` | 5 endpoint API; nạp model **một lần** lúc khởi động |
| `backend/tts/base.py` | Protocol `TTSEngine` — lớp cách ly model |
| `backend/tts/stub.py` | Engine giả lập hiện hành (chưa đọc được chữ) |
| `backend/audio.py` | Chuẩn hoá mẫu giọng: mono, 24kHz, cắt lặng, chuẩn âm lượng |
| `backend/voices.py` | Thư viện giọng (WAV + JSON, không dùng database) |
| `backend/config.py` | Đường dẫn, ngưỡng, `pick_device()` |

### Quy tắc quan trọng

**Model nạp một lần, giữ trong bộ nhớ.** Với 8GB RAM, nạp lại mỗi request là
cách nhanh nhất để treo máy. Xem `lifespan` trong `main.py`.

**Mọi thứ chỉ được biết tới `TTSEngine`, không biết engine cụ thể.** Đổi model
= thêm một file trong `backend/tts/` + sửa một dòng ở `main.py`. Đừng để chi
tiết của model rò rỉ ra ngoài thư mục `tts/`.

**Văn bản dài phải tách câu rồi ghép** (Giai đoạn 5), không đưa cả bài vào một
lần — RAM không chịu nổi.

## Model và giấy phép — ĐỌC KỸ TRƯỚC KHI ĐỔI

Model đã chọn: **F5-TTS-Vietnamese-ViVoice** (train 1000 giờ tiếng Việt).

**Giấy phép CC-BY-NC-SA-4.0 — cấm dùng thương mại.** Ràng buộc này không lách
được: F5-TTS pretrain trên bộ dữ liệu Emilia (BY-NC 4.0) nên **mọi** model họ
F5-TTS đều thừa hưởng, kể cả khi mã nguồn F5-TTS là MIT. Code MIT, nhưng
trọng số mới là thứ quyết định. Toàn bộ model clone giọng tiếng Việt hiện có
đều vướng (viXTTS dùng CPML, cũng cấm).

Nếu dự án chuyển sang mục đích thương mại: đổi sang **Piper `vi_VN` (MIT) +
OpenVoice v2 tone converter (MIT)**. Clone kém giống hơn rõ rệt nhưng sạch
pháp lý.

## Trạng thái — cả 5 giai đoạn đã xong

- [x] GĐ1 — Môi trường: venv 3.11 + PyTorch MPS
- [x] GĐ2 — Backend FastAPI + lớp trừu tượng engine
- [x] GĐ3 — Frontend: soạn thảo, thư viện giọng, ghi âm mẫu
- [x] GĐ4 — F5-TTS tiếng Việt chạy thật trên MPS
- [x] GĐ5 — Tách câu + ghép, streaming, xuất WAV/MP3

`tts/stub.py` vẫn còn để thử đường ống mà không cần nạp model 1.3GB — đổi một
dòng ở `main.py` là dùng lại được.

## Những chỗ đã trả giá để tìm ra — đừng phá

**Checkpoint phải rút gọn.** File trên HuggingFace nặng 5.39GB vì là checkpoint
TRAIN (trọng số EMA + trọng số thường + trạng thái optimizer). Suy luận chỉ cần
EMA ≈ 1.35GB. `load_checkpoint` của f5-tts gọi `torch.load` KHÔNG mmap, nhồi cả
5.39GB vào RAM — máy 8GB chết ngay. `_slim_checkpoint()` trong `tts/f5.py` trích
riêng EMA (dùng `mmap=True`) ra `models/f5_vi_ema.safetensors` một lần. RAM đỉnh
xuống còn 0.86GB.

**`NFE_STEP = 4`** (xem `config.py`) là núm tốc độ, người dùng chọn sau khi nghe
so sánh 4 mức. Mặc định 32 chậm gấp 8.6 lần. Muốn đổi thì phải nghe lại.

**Bộ nhớ đệm mẫu giọng** trong `F5Engine._ref_cache`. `preprocess_ref_audio_text`
đọc file mẫu từ đĩa, cắt lặng, xén 12s — kết quả không phụ thuộc văn bản, mà văn
bản dài bị tách thành hàng trăm đoạn. Bỏ đệm là làm lại hàng trăm lần.

**Cần ffmpeg** (`brew install ffmpeg`). `utils_infer.py:403` gọi
`torchaudio.load`, uỷ thác cho torchcodec, đòi libavutil. Không có là chết khi
đọc giọng mẫu. Cũng dùng cho xuất MP3.

**Chỉ chạy MỘT tiến trình uvicorn.** Mỗi tiến trình nạp một bản model; hai bản
trên máy 8GB làm thrash swap và tốc độ tụt từ 4.5x xuống 98.8x. Cẩn thận với
`--reload`: nó sinh tiến trình cha-con, giết con thì cha đẻ lại.

**F5-TTS KHÔNG có giọng mặc định.** Nó là zero-shot cloning, luôn cần mẫu.
`engine.needs_reference` báo qua `/api/health`; frontend dựa vào đó để ẩn ô
"Giọng mặc định". Đừng bày ô đó ra rồi báo lỗi khi bấm.

**F5-TTS chỉ dùng 12 giây đầu** của mẫu giọng (`MAX_REF_SECONDS = 30` là thừa,
chưa hạ vì cần bàn với người dùng trước — xem AGENTS.md §7).

## Git

- Nhánh mặc định trên GitHub là `main`; công việc merge vào **`develop`**.
- PR luôn target `develop`.
- **`Closes #N` không tự đóng issue** vì PR nhắm vào `develop` chứ không phải
  nhánh mặc định `main`. Phải `gh issue close N` thủ công sau khi merge.
- Không bao giờ commit `.venv/`, `storage/`, `models/` (đã có trong
  `.gitignore`). `storage/` chứa mẫu giọng thật của người dùng.
