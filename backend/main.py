"""API của app Chuyển Âm.

Chạy:  .venv/bin/uvicorn backend.main:app --reload
"""

from __future__ import annotations

import base64
import json
import os
import subprocess
import tempfile
from collections.abc import Iterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

import numpy as np
import soundfile as sf
from fastapi import Body, FastAPI, File, Form, HTTPException, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field
from starlette.background import BackgroundTask

from . import audio, voices
from .config import (
    CHUNK_CHARS,
    GAP_SECONDS,
    MAX_TEXT_CHARS,
    SAMPLE_RATE,
    ensure_dirs,
    pick_device,
)
from .text import chunk_text
from .tts.base import TTSEngine
from .tts.f5 import F5Engine

# Model nạp một lần lúc khởi động rồi giữ trong bộ nhớ. Với 8GB RAM, nạp lại
# mỗi request là cách nhanh nhất để treo máy.
#
# Đổi engine = đổi đúng dòng này. StubEngine (tts/stub.py) vẫn dùng được để
# thử đường ống mà không cần nạp model 1.3GB.
engine: TTSEngine = F5Engine()


@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_dirs()
    print(f"[chuyenam] thiết bị : {pick_device()}")
    print(f"[chuyenam] engine   : {engine.name}")
    engine.load()
    print("[chuyenam] sẵn sàng")
    yield


app = FastAPI(title="Chuyển Âm", lifespan=lifespan)

# Frontend chạy ở cổng khác lúc phát triển (Vite: 5173).
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class VoiceOut(BaseModel):
    id: str
    name: str
    ref_text: str
    duration: float


class TTSIn(BaseModel):
    text: str = Field(min_length=1, max_length=MAX_TEXT_CHARS)
    voice_id: str | None = None
    # WAV 24kHz mono ~2.9MB/phút; MP3 128k nhỏ hơn cỡ 6 lần.
    format: Literal["wav", "mp3"] = "wav"


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "engine": engine.name,
        "device": pick_device(),
        "sample_rate": SAMPLE_RATE,
        "voices": len(voices.list_voices()),
        # Frontend dựa vào cờ này để biết có bày ô "Giọng mặc định" hay không.
        # F5-TTS là zero-shot cloning nên không có giọng nào để mặc định cả.
        "needs_reference": engine.needs_reference,
        "max_chars": MAX_TEXT_CHARS,
    }


@app.get("/api/voices", response_model=list[VoiceOut])
def get_voices() -> list[VoiceOut]:
    return [VoiceOut(**v.__dict__) for v in voices.list_voices()]


@app.post("/api/voices", response_model=VoiceOut, status_code=201)
async def add_voice(
    name: str = Form(...),
    ref_text: str = Form(""),
    sample: UploadFile = File(...),
) -> VoiceOut:
    raw = await sample.read()
    try:
        voice = voices.register(name=name, ref_text=ref_text, raw_audio=raw)
    except audio.AudioError as exc:
        # Đây là lỗi người dùng sửa được (thu lại mẫu), không phải lỗi hệ thống.
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return VoiceOut(**voice.__dict__)


@app.delete("/api/voices/{voice_id}", status_code=204)
def remove_voice(voice_id: str) -> Response:
    if not voices.delete(voice_id):
        raise HTTPException(status_code=404, detail="Không tìm thấy giọng này.")
    return Response(status_code=204)


def _resolve_voice(voice_id: str | None) -> tuple[Path | None, str]:
    """Đổi voice_id thành (đường dẫn mẫu, nội dung mẫu). Ném HTTPException."""
    if not voice_id:
        if engine.needs_reference:
            raise HTTPException(
                status_code=400,
                detail="Engine này cần một giọng mẫu — hãy chọn hoặc thêm một giọng.",
            )
        return None, ""

    voice = voices.get(voice_id)
    if voice is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy giọng này.")
    return voice.path, voice.ref_text


@app.post("/api/convert/mp3")
async def convert_mp3(file: UploadFile = File(...)) -> FileResponse:
    """Chuyển WAV có sẵn sang MP3.

    Frontend đã giữ audio vừa tạo trong bộ nhớ rồi. Gọi lại /api/tts với
    format=mp3 sẽ bắt model đọc lại từ đầu — hàng phút chờ cho đúng một kết
    quả đã có. Endpoint này chỉ mã hoá lại, mất chưa tới một giây.
    """
    tmp_wav = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    tmp_wav.write(await file.read())
    tmp_wav.close()
    mp3 = tmp_wav.name.replace(".wav", ".mp3")

    try:
        audio.wav_to_mp3(Path(tmp_wav.name), Path(mp3))
    except (subprocess.CalledProcessError, FileNotFoundError) as exc:
        raise HTTPException(
            status_code=500, detail="Không chuyển được sang MP3 — kiểm tra ffmpeg."
        ) from exc
    finally:
        os.unlink(tmp_wav.name)

    return FileResponse(
        mp3,
        media_type="audio/mpeg",
        filename="chuyenam.mp3",
        background=BackgroundTask(os.unlink, mp3),
    )


@app.post("/api/tts/stream")
def synthesize_stream(payload: TTSIn = Body(...)) -> StreamingResponse:
    """Trả từng đoạn ngay khi tổng hợp xong, thay vì chờ hết cả bài.

    Không giảm tổng thời gian, nhưng người dùng nghe được câu đầu sau vài giây
    thay vì ngồi nhìn màn hình. Với bài dài đây là khác biệt giữa dùng được và
    tưởng app treo.

    Mỗi dòng là một JSON độc lập (NDJSON), audio là WAV base64 — client giải
    mã được ngay từng đoạn mà không cần chờ dòng tiếp theo.
    """
    ref_audio, ref_text = _resolve_voice(payload.voice_id)

    chunks = chunk_text(payload.text, CHUNK_CHARS)
    if not chunks:
        raise HTTPException(status_code=400, detail="Văn bản không có nội dung để đọc.")

    def stream() -> Iterator[str]:
        for i, chunk in enumerate(chunks):
            wave = engine.synthesize(chunk, ref_audio=ref_audio, ref_text=ref_text)
            yield json.dumps(
                {
                    "i": i,
                    "n": len(chunks),
                    "text": chunk,
                    "audio": base64.b64encode(audio.to_wav_bytes(wave)).decode(),
                },
                ensure_ascii=False,
            ) + "\n"

    return StreamingResponse(
        stream(),
        media_type="application/x-ndjson",
        # Tắt đệm của proxy để từng đoạn tới client ngay lập tức.
        headers={"X-Accel-Buffering": "no", "Cache-Control": "no-cache"},
    )


@app.post("/api/tts")
def synthesize(payload: TTSIn = Body(...)) -> FileResponse:
    ref_audio, ref_text = _resolve_voice(payload.voice_id)

    chunks = chunk_text(payload.text, CHUNK_CHARS)
    if not chunks:
        raise HTTPException(status_code=400, detail="Văn bản không có nội dung để đọc.")

    gap = np.zeros(int(GAP_SECONDS * SAMPLE_RATE), dtype=np.float32)

    # Ghi thẳng từng đoạn ra đĩa thay vì dồn cả bài vào RAM rồi mới xuất.
    # Với 100.000 ký tự (~2 tiếng audio) cách cũ ngốn khoảng 1GB; cách này
    # giữ RAM ở mức một đoạn, bất kể văn bản dài bao nhiêu.
    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    tmp.close()
    try:
        with sf.SoundFile(
            tmp.name, "w", samplerate=SAMPLE_RATE, channels=1, subtype="PCM_16"
        ) as out:
            for i, chunk in enumerate(chunks):
                out.write(engine.synthesize(chunk, ref_audio=ref_audio, ref_text=ref_text))
                if i < len(chunks) - 1:
                    out.write(gap)
    except Exception:
        os.unlink(tmp.name)
        raise

    print(f"[chuyenam] đọc {len(payload.text)} ký tự trong {len(chunks)} đoạn")

    if payload.format == "mp3":
        mp3 = tmp.name.replace(".wav", ".mp3")
        try:
            audio.wav_to_mp3(Path(tmp.name), Path(mp3))
        except (subprocess.CalledProcessError, FileNotFoundError) as exc:
            os.unlink(tmp.name)
            raise HTTPException(
                status_code=500,
                detail="Không chuyển được sang MP3. Kiểm tra ffmpeg đã cài chưa.",
            ) from exc
        os.unlink(tmp.name)  # bản WAV không cần nữa
        return FileResponse(
            mp3,
            media_type="audio/mpeg",
            filename="chuyenam.mp3",
            content_disposition_type="inline",
            background=BackgroundTask(os.unlink, mp3),
        )

    return FileResponse(
        tmp.name,
        media_type="audio/wav",
        filename="chuyenam.wav",
        content_disposition_type="inline",
        # Xoá file tạm sau khi đã gửi xong cho client.
        background=BackgroundTask(os.unlink, tmp.name),
    )
