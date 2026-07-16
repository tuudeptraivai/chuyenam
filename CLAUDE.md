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

## Trạng thái

- [x] GĐ1 — Môi trường: venv 3.11 + PyTorch MPS
- [x] GĐ2 — Backend FastAPI + engine giả lập
- [ ] GĐ3 — Frontend
- [ ] GĐ4 — Cắm F5-TTS thật thay `tts/stub.py`
- [ ] GĐ5 — Tách câu + ghép, streaming, xuất WAV/MP3

**Engine hiện tại là giả lập** — phát âm ngân nga đúng độ dài, chưa đọc được
chữ. Đây là chủ ý: dựng và kiểm thử đường ống trước khi tải model 1000h.

## Git

- Nhánh mặc định trên GitHub là `main`; công việc merge vào **`develop`**.
- PR luôn target `develop`.
- **`Closes #N` không tự đóng issue** vì PR nhắm vào `develop` chứ không phải
  nhánh mặc định `main`. Phải `gh issue close N` thủ công sau khi merge.
- Không bao giờ commit `.venv/`, `storage/`, `models/` (đã có trong
  `.gitignore`). `storage/` chứa mẫu giọng thật của người dùng.
