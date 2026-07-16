# Chuyển Âm — Web app text-to-speech + clone giọng tiếng Việt

Chuyển văn bản tiếng Việt thành giọng nói, có thể clone giọng thật từ mẫu ghi âm ngắn.
Chạy hoàn toàn trên máy (localhost). Không dùng API bên thứ ba. Không tốn phí.

## Ràng buộc dự án

- **Ngôn ngữ đọc**: tiếng Việt
- **Mục đích**: cá nhân / học tập — **không dùng thương mại** (xem phần Giấy phép)
- **Máy**: MacBook Apple M1, 8GB RAM, macOS 26.5

## Kiến trúc

```text
Trình duyệt (frontend JS)  ──HTTP──>  FastAPI (localhost:8000)
  - nhập văn bản                        - nạp model 1 lần lúc khởi động
  - ghi âm mẫu giọng                    - F5-TTS-Vietnamese-ViVoice (PyTorch + MPS)
  - nghe / tải audio                    - trả về WAV
```

Có backend Python vì các model clone giọng đều là PyTorch. Backend chạy trên
`localhost` của chính máy bạn nên vẫn là zero chi phí, zero dịch vụ ngoài.

## Model: F5-TTS-Vietnamese-ViVoice

Chọn model này vì train trên 1000 giờ tiếng Việt — clone giống nhất trong các
lựa chọn hiện có.

Các lựa chọn đã cân nhắc và loại:

| Model | Lý do loại |
|---|---|
| viXTTS | Không còn được bảo trì; đọc kém với câu dưới 10 từ |
| F5-TTS-Vietnamese-100h | Cùng kiến trúc nhưng ít dữ liệu hơn 10 lần |
| EraX-Smile-Female-F5 | Chỉ giọng nữ; ít dữ liệu hơn |
| OpenVoice v2 | Không có tiếng Việt trong bộ giọng nền |
| Piper vi_VN | Giọng cố định, không clone được |

## Giấy phép — ĐỌC KỸ

**Model này là CC-BY-NC-SA-4.0: cấm dùng thương mại.**

Ràng buộc này không thể lách. Gốc rễ: F5-TTS được pretrain bằng bộ dữ liệu
Emilia (BY-NC 4.0), nên **mọi** model thuộc họ F5-TTS đều thừa hưởng ràng buộc
phi thương mại — kể cả khi mã nguồn F5-TTS là MIT. Code MIT, nhưng trọng số
mới là thứ quyết định.

Điều này đúng với toàn bộ model clone giọng tiếng Việt hiện có (viXTTS dùng
giấy phép CPML, cũng cấm thương mại).

Nếu sau này cần dùng thương mại: phải đổi sang **Piper `vi_VN` (MIT) +
OpenVoice v2 tone converter (MIT)**. Clone kém giống hơn rõ rệt nhưng sạch về
pháp lý. Backend được thiết kế tách lớp model để việc đổi này chỉ đụng vào một
module.

## Lộ trình

- [x] **GĐ 1** — Môi trường: venv Python 3.11 + PyTorch MPS
- [x] **GĐ 2** — Backend FastAPI: endpoint TTS, đăng ký giọng, xử lý mẫu
- [x] **GĐ 3** — Frontend: nhập text, ghi âm mẫu, nghe/tải kết quả
- [x] **GĐ 4** — Clone giọng: F5-TTS tiếng Việt chạy thật trên MPS
- [x] **GĐ 5** — Tách câu + ghép, streaming, xuất WAV/MP3

## Số đo thật trên M1 8GB

| | |
|---|---|
| Trọng số (sau khi rút gọn) | **1.3 GB** (gốc 5.39 GB) |
| RAM đỉnh khi suy luận | **0.86 GB** |
| RAM khi đọc 100.000 ký tự | **+2 MB** (ghi thẳng ra đĩa từng đoạn) |
| Tốc độ, bài dài | **~1.2x** thời gian thực |
| Nghe được câu đầu (bài ~8.000 ký tự) | **38s** thay vì 234s |
| Xuất MP3 | 0.4s, nhỏ hơn WAV 3 lần |

## Chạy backend

Cần **ffmpeg** một lần: `brew install ffmpeg`

**Terminal 1 — backend** (cổng 8000):

```bash
.venv/bin/uvicorn backend.main:app
```

**Terminal 2 — frontend** (cổng 5173):

```bash
cd frontend && ../.venv/bin/python -m http.server 5173 --bind 127.0.0.1
```

Rồi mở <http://127.0.0.1:5173>

Lần chạy đầu tải model ~5.4GB từ HuggingFace rồi tự rút gọn còn 1.3GB; các lần
sau khởi động trong khoảng 10 giây.

| Endpoint | Việc |
|---|---|
| `GET /api/health` | Trạng thái, engine, thiết bị, `needs_reference` |
| `GET /api/voices` | Danh sách giọng đã đăng ký |
| `POST /api/voices` | Đăng ký giọng mới (form: `name`, `ref_text`, `sample`) |
| `DELETE /api/voices/{id}` | Xoá giọng |
| `POST /api/tts` | Đọc cả bài (json: `text`, `voice_id`, `format`) → WAV/MP3 |
| `POST /api/tts/stream` | Đọc theo đoạn, trả NDJSON ngay khi xong từng đoạn |
| `POST /api/convert/mp3` | Chuyển WAV có sẵn sang MP3 (không đọc lại) |

### Ba cái bẫy đã trả giá để biết

**Cổng 5173 là bắt buộc** — backend chỉ mở CORS cho đúng cổng này. Mở
`index.html` bằng `file://` sẽ hỏng CORS.

**Chỉ chạy MỘT tiến trình uvicorn.** Mỗi tiến trình nạp một bản model; hai bản
trên máy 8GB làm thrash swap, tốc độ tụt từ 4.5x xuống 98.8x. `--reload` sinh
tiến trình cha-con nên dễ sót.

**F5-TTS không có giọng mặc định** — nó là zero-shot cloning, phải đăng ký một
giọng mẫu trước khi đọc được gì.

## Lưu ý về 8GB RAM

Đây là ràng buộc thật, không phải cảnh báo cho có:

- Model nạp **một lần** lúc khởi động, không nạp lại mỗi request
- Văn bản dài phải tách theo câu rồi ghép — không đưa cả bài vào một lần
- Nên đóng bớt ứng dụng nặng khi chạy

## Cài đặt

```bash
/opt/homebrew/bin/python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python check_mps.py    # xác nhận GPU M1 dùng được
```

Máy đã có sẵn Python 3.11 qua Homebrew. Bản Python 3.14 mặc định của hệ thống
**không dùng được** cho dự án này — PyTorch chưa hỗ trợ 3.14. venv là thư mục
độc lập, không ảnh hưởng bản mặc định.
